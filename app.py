import json
import os
import tempfile
from pathlib import Path

import gradio as gr

from pakka.export import save_workbook
from pakka.files import as_images
from pakka.guard import judge
from pakka.match import read_2b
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
        note = f'This page contains an instruction aimed at the reader: "{verdict["injection"]}". Only amounts that the arithmetic on the bill proves are accepted.'
    return rows, f"{note} Read in {record['seconds']}s.", record["transcript"]["text"]


def many(paths, listed):
    if not paths:
        raise gr.Error("Upload one or more bills first.")
    try:
        entries = read_2b(listed) if listed else None
    except ValueError as error:
        raise gr.Error(str(error))
    verdicts = [(Path(p).name, judge(read_page(model, p, "gst_bill"), thresholds.get("gst_bill", 1.0))) for path in paths for p in as_images(path)]
    return save_workbook(verdicts, os.path.join(tempfile.mkdtemp(), "pakka_bills.xlsx"), entries)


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
    gr.Markdown("### Many GST bills to one Excel sheet\nAccepted values are filled in. Values that need a person stay empty and are marked. Add your GSTR-2B file from the GST portal to see which bills match it.")
    with gr.Row():
        stack = gr.File(file_count="multiple", file_types=["image", ".pdf", ".heic"], type="filepath", label="GST bills")
        listed = gr.File(file_types=[".xlsx", ".csv"], type="filepath", label="GSTR-2B file (optional)")
        sheet = gr.File(label="Excel sheet")
    gr.Button("Make the sheet").click(many, [stack, listed], sheet)
    button.click(check, [image, kind], [table, note, page])

if __name__ == "__main__":
    demo.launch(share=os.environ.get("SHARE") == "1")
