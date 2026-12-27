import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
colab = "--colab" in sys.argv
round_two = "--round2" in sys.argv
base = "/content" if colab else "/kaggle/working"
mode = "4bit" if colab else "fp16"
secret = ('from google.colab import userdata\n\nos.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")' if colab else
          'from kaggle_secrets import UserSecretsClient\n\nos.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")')
needs = "a T4 GPU and a Colab secret" if colab else "GPU T4 x2, Internet on, and a Kaggle secret"
cells = []


def add(kind, text):
    cell = {"cell_type": kind, "id": f"c{len(cells)}", "metadata": {}, "source": text.strip("\n").splitlines(True)}
    if kind == "code":
        cell |= {"execution_count": None, "outputs": []}
    cells.append(cell)


add("markdown", f"# Pakka: full Patram 1.5 run\nNeeds {needs} named `HF_TOKEN`.")
add("code", f"!mkdir -p {base}/pakka/pakka {base}/pakka/scripts {base}/pakka/tests {base}/pakka/demo\n%cd {base}/pakka")
files = [*sorted(root.glob("pakka/*.py")), *sorted(root.glob("scripts/*.py")), *sorted(root.glob("tests/*.py")),
         root / "app.py", root / "requirements.txt", root / "README.md", root / "demo" / "template.html"]
for path in files:
    if path.read_text().strip():
        add("code", f"%%writefile {path.relative_to(root)}\n{path.read_text()}")
add("code", "!touch pakka/__init__.py\n!pip install -q transformers==4.57.6 accelerate einops bitsandbytes datasets\n!nvidia-smi --query-gpu=name,memory.total --format=csv\n!python -m pytest -q tests")
add("code", f"import os\n{secret}\nprint(bool(os.environ['HF_TOKEN']))")
if round_two:
    add("code", """!test -f results/round2 || (rm -rf results data && mkdir results && touch results/round2)
!python scripts/make_data.py --only-bills
import json
pages = json.load(open("data/pages.json"))
pages = [p for p in pages if p["round"] == 2 or p["split"] == "dev"]
pages.sort(key=lambda p: p["split"] != "dev")
json.dump(pages, open("data/pages.json", "w"), indent=1)
print(len(pages))""")
else:
    add("code", "!python scripts/make_data.py")
add("markdown", "## Smoke test\nThe long run starts only if at least 5 of 8 fields on one clean bill are read correctly.")
add("code", """
import json
from pakka.guard import first_pass
from pakka.schema import normalise

MODE = "__MODE__"
pages = json.load(open("data/pages.json"))
page = next(p for p in pages if p["condition"] == "clean" and p["split"] == "dev")
json.dump([page], open("/tmp/one.json", "w"))
!rm -f /tmp/one.jsonl
!python scripts/run_patram.py --mode {MODE} --data /tmp/one.json --out /tmp/one.jsonl
record = json.loads(open("/tmp/one.jsonl").readline())
print(record["extract"], record["transcript"]["text"], sep="\\n\\n")
values = first_pass(record)[0] or {}
right = sum(values.get(f) == normalise(f, t, "gst_bill") for f, t in page["truth"].items())
print("Correct fields:", right, "of 8")
assert right >= 5
""".replace("__MODE__", mode))
add("code", "!python scripts/run_patram.py --mode {MODE}")
if round_two:
    add("code", f"!cd {base} && python -m zipfile -c round2.zip pakka/results pakka/data/pages.json && ls -la {base}")
else:
    add("code", "!python scripts/evaluate.py\n!python scripts/make_demo.py")
if not round_two:
    add("code", f"import shutil\nshutil.make_archive('{base}/pakka_results', 'zip', '{base}/pakka')")
notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                         "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
if colab:
    notebook["metadata"] |= {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []}}
name = "colab_run.ipynb" if colab else "kaggle_round2.ipynb" if round_two else "kaggle_run.ipynb"
(root / name).write_text(json.dumps(notebook, indent=1))
print(f"{len(cells)} cells written to {name}")
