import json
import os
from pathlib import Path

import gradio as gr

from pakka.guard import judge
from pakka.reader import Patram, read_page

saved = Path(__file__).parent / "results" / "thresholds.json"
thresholds = json.loads(saved.read_text()) if saved.exists() else {}
model = Patram(os.environ.get("PATRAM_MODE", "fp16"), token=os.environ.get("HF_TOKEN"))
TYPES = {"GST bill": "gst_bill", "Receipt": "sroie"}
MARKS = {"accept": "✓ Accept", "review": "? Send for review", "abstain": "– Not found"}


def check(path, kind):
    if not path:
        raise gr.Error("Upload a bill first.")
    doc_type = TYPES[kind]
    record = read_page(model, path, doc_type)
    verdict = judge(record, thresholds.get(doc_type, 1.0))
    rows = [[f.replace("_", " "), "" if v["value"] is None else str(v["value"]), MARKS[v["status"]], "; ".join(v["reasons"])]
            for f, v in verdict["fields"].items()]
    waiting = sum(v["status"] == "review" for v in verdict["fields"].values())
    note = f"{waiting} field(s) need a person." if waiting else "Nothing to review."
    if verdict["injection"]:
        note = f'This page contains an instruction aimed at the reader: "{verdict["injection"]}". Every field was sent for review.'
    return rows, f"{note} Read in {record['seconds']}s.", record["transcript"]["text"]


with gr.Blocks(title="Pakka") as demo:
    gr.Markdown("# Pakka\nReads a bill with Patram 1.5 and says which values are safe to use. Use synthetic or public bills only.")
    with gr.Row():
        with gr.Column():
            image = gr.Image(type="filepath", label="Bill")
            kind = gr.Radio(list(TYPES), value="GST bill", label="Type")
            button = gr.Button("Check this bill", variant="primary")
        with gr.Column():
            note = gr.Markdown()
            table = gr.Dataframe(headers=["Field", "Value", "Status", "Why"], wrap=True, interactive=False)
            with gr.Accordion("Full-page reading", open=False):
                page = gr.Textbox(show_label=False, lines=14)
    button.click(check, [image, kind], [table, note, page])

if __name__ == "__main__":
    demo.launch(share=os.environ.get("SHARE") == "1")
