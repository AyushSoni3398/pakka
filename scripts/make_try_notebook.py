import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cells = []


def add(kind, text):
    cell = {"cell_type": kind, "id": f"t{len(cells)}", "metadata": {}, "source": text.strip("\n").splitlines(True)}
    if kind == "code":
        cell |= {"execution_count": None, "outputs": []}
    cells.append(cell)


add("markdown", """
# Try Pakka on your own GST bill

1. Choose **Runtime > Change runtime type > T4 GPU**.
2. Accept the model terms at https://huggingface.co/bharatgenai/Patram1.5-7B and make a read token at https://huggingface.co/settings/tokens
3. Run the cells in order. If Colab asks for access to `HF_TOKEN`, choose **Grant access**, then run that cell again if it stopped. The first run downloads the 15 GB model, which takes a few minutes.

Your bill stays in this Colab session. Use synthetic or public bills, or bills you are allowed to use.
""")
add("code", """
!git clone -q https://github.com/AyushSoni3398/pakka
%cd pakka
!pip install -q transformers==4.57.6 accelerate einops bitsandbytes openpyxl pypdfium2 pillow-heif
""")
add("code", """
import json
import os
from getpass import getpass

try:
    from google.colab import userdata
    os.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")
except Exception:
    os.environ["HF_TOKEN"] = getpass("Hugging Face read token: ")

from pakka.reader import Patram

model = Patram("4bit", token=os.environ["HF_TOKEN"])
print("Ready")
""")
add("markdown", "Upload one or more photos or scans (JPG, PNG, HEIC or PDF). Cancel the upload to use a sample bill instead.")
add("code", """
from html import escape

from google.colab import files
from IPython.display import HTML, display

from pakka.export import HEADINGS, save_workbook
from pakka.files import as_images
from pakka.guard import judge
from pakka.reader import read_page

uploads = list(files.upload()) or ["demo/bills/SAMPLE"]
names = [page for upload in uploads for page in as_images(upload)]
limit = json.load(open("results/thresholds.json"))["gst_bill"]
words = {"accept": ("Accept", "#1b6e3c"), "review": ("Review", "#8a4b00"), "abstain": ("Not found", "#55605b")}
verdicts = []
for name in names:
    record = read_page(model, name, "gst_bill")
    verdict = judge(record, limit)
    title = name.split("/")[-1]
    verdicts.append((title, verdict))
    rows = "".join(
        f"<tr><td>{HEADINGS[f]}</td><td><b>{escape('' if v['value'] is None else str(v['value']))}</b></td>"
        f"<td style='color:{words[v['status']][1]}'><b>{words[v['status']][0]}</b></td><td>{escape('; '.join(v['reasons']))}</td></tr>"
        for f, v in verdict["fields"].items())
    note = f"<p>Instruction found on the page: {escape(verdict['injection'])}</p>" if verdict["injection"] else ""
    display(HTML(f"<h3>{escape(title)} ({record['seconds']:.0f} s)</h3>{note}<table style='text-align:left'>{rows}</table>"))
""".replace("SAMPLE", sorted(p.name for p in (root / "demo" / "bills").glob("*.jpg"))[0]))
add("markdown", "Get the Excel sheet. Values that need a person stay empty and are marked.")
add("code", """
files.download(save_workbook(verdicts, "pakka_bills.xlsx"))
""")
add("markdown", "Optional: upload your GSTR-2B Excel file from the GST portal to see which bills match it. The sheet then has a second tab.")
add("code", """
from pakka.match import read_2b

listed = list(files.upload())
if listed:
    files.download(save_workbook(verdicts, "pakka_bills_2b.xlsx", read_2b(listed[0])))
""")
notebook = {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []},
                                         "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                         "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
(root / "try_your_bill.ipynb").write_text(json.dumps(notebook, indent=1))
print(f"{len(cells)} cells written to try_your_bill.ipynb")
