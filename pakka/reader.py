import json
import re
import time

import torch
from PIL import Image, ImageFilter, ImageOps

from .guard import HEADER, unseen
from .injection import noted_by_patram
from .prompts import AMOUNTS_BLOCK, EXTRACT, READER_NOTES, TRANSCRIBE, WRITTEN_FOR, reread
from .schema import FIELDS, GST, first_json

MODEL_ID = "bharatgenai/Patram1.5-7B"


def field_confidence(tokens, probs, fields):
    text = "".join(tokens)
    starts, position = [], 0
    for token in tokens:
        starts.append(position)
        position += len(token)
    result = {}
    for f in fields:
        match = re.search(rf'"{f}"\s*:\s*("[^"]*"|[^,\}}\n]+)', text)
        if match:
            low, high = match.span(1)
            inside = [p for s, t, p in zip(starts, tokens, probs) if s < high and s + len(t) > low]
            result[f] = round(min(inside), 4) if inside else None
    return result


def load_page(path, limit=1600):
    image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    image.thumbnail((limit, limit), Image.LANCZOS)
    return image


def close_up(image, part):
    w, h = image.size
    box = (0, 0, w, int(h * 0.5)) if part == "top" else (0, int(h * 0.35), w, h)
    crop = image.crop(box)
    scale = min(1.8, 1800 / max(crop.size))
    crop = crop.resize((int(crop.width * scale), int(crop.height * scale)), Image.LANCZOS)
    return ImageOps.autocontrast(crop, cutoff=1).filter(ImageFilter.UnsharpMask(2, 120, 2))


class Patram:
    def __init__(self, mode="fp16", device=0, token=None):
        from transformers import AutoModelForImageTextToText, AutoProcessor, BitsAndBytesConfig

        options = {"trust_remote_code": True, "token": token}
        self.mode = mode
        self.processor = AutoProcessor.from_pretrained(MODEL_ID, **options)
        if mode == "4bit":
            options["device_map"] = {"": device}
            options["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                bnb_4bit_compute_dtype=torch.float16,
                llm_int8_skip_modules=["vision_tower", "adapter", "model.vision_tower", "model.adapter", "lm_head"])
        else:
            options["device_map"] = "auto"
        self.model = AutoModelForImageTextToText.from_pretrained(
            MODEL_ID, torch_dtype=torch.bfloat16 if mode == "bf16" else torch.float16, **options).eval()
        self.tokenizer = self.processor.tokenizer

    def prepare(self, image, prompt):
        messages = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": prompt}]}]
        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        return self.processor(text=text, images=[image], return_tensors="pt").to(self.model.device)

    @torch.inference_mode()
    def ask(self, image, prompt, limit=700, fields=None):
        inputs = self.prepare(image, prompt)
        output = self.model.generate(
            **inputs, max_new_tokens=limit, do_sample=False,
            return_dict_in_generate=True, output_scores=bool(fields))
        ids = output.sequences[0][inputs["input_ids"].shape[1]:]
        text = self.tokenizer.decode(ids, skip_special_tokens=True).strip()
        confidence = None
        if fields:
            probs = [torch.softmax(s[0].float(), -1)[i].item() for s, i in zip(output.scores, ids)]
            tokens = [self.tokenizer.decode([i], skip_special_tokens=True) for i in ids.tolist()]
            confidence = field_confidence(tokens, probs, fields)
        return text, confidence


def look_closer(model, image, record):
    done = first_json(record["reread"]["text"]) if record.get("reread") else {}
    fields, _ = unseen(record)

    def look(part, group):
        if group:
            answer = first_json(model.ask(close_up(image, part), reread(group), limit=250)[0]) or {}
            done.update({f: answer.get(f) for f in group})

    look("top", [f for f in fields if f in HEADER])
    look("bottom", [f for f in fields if f not in HEADER])
    if done:
        record["reread"] = {"fields": list(done), "text": json.dumps(done)}
        look("bottom", unseen(record)[1])
        record["reread"] = {"fields": list(done), "text": json.dumps(done), "both_parts": True}
    return record


def read_parts(model, image, record):
    if record["doc_type"] == GST and "amounts_block" not in record:
        record["amounts_block"] = model.ask(image, AMOUNTS_BLOCK, limit=250)[0]
        record["reader_notes"] = model.ask(image, READER_NOTES, limit=120)[0]
    note = noted_by_patram(record.get("reader_notes"), record["transcript"]["text"])
    if note and "note_for" not in record:
        record["note_for"] = model.ask(image, WRITTEN_FOR.format(line=" ".join(note.split())[:300]), limit=10)[0]
    return record


def read_page(model, path, doc_type, page_id=None):
    start = time.time()
    image = load_page(path)
    text, confidence = model.ask(image, EXTRACT[doc_type], fields=FIELDS[doc_type])
    record = {"id": page_id or str(path), "doc_type": doc_type,
              "extract": {"text": text, "confidence": confidence}}
    record["extract_seconds"] = round(time.time() - start, 2)
    record["transcript"] = {"text": model.ask(image, TRANSCRIBE, limit=1200)[0]}
    read_parts(model, image, record)
    look_closer(model, image, record)
    record["seconds"] = round(time.time() - start, 2)
    return record
