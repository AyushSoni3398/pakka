import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
colab = "--colab" in sys.argv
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


add("markdown", f"""# Pakka: read the test pages again with Patram 1.5
Needs {needs} named `HF_TOKEN`. Accept the model terms at https://huggingface.co/bharatgenai/Patram1.5-7B first.

New readings go to `rerun/readings.jsonl`. Pages that you do not read again keep the saved readings, so a short run also works.""")
add("code", f"!git clone -q https://github.com/AyushSoni3398/pakka {base}/pakka\n%cd {base}/pakka\n"
            "!pip install -q transformers==4.57.6 accelerate einops bitsandbytes datasets\n!python -m pytest -q tests")
add("code", f"import os\n{secret}\nprint(bool(os.environ['HF_TOKEN']))")
add("code", "!python scripts/make_data.py")
add("markdown", "Set `PAGES` to `\"\"` to read everything. That takes several hours. The run continues where it stopped if you start this cell again.")
add("code", f"""PAGES = "--limit 20"
!python scripts/run_patram.py --mode {mode} --out rerun/readings.jsonl {{PAGES}}""")
add("code", "!python scripts/evaluate.py --readings results/readings.jsonl rerun/readings.jsonl --out rerun/results")
notebook = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                         "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
if colab:
    notebook["metadata"] |= {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []}}
name = "colab_run.ipynb" if colab else "kaggle_run.ipynb"
(root / name).write_text(json.dumps(notebook, indent=1))
print(f"{len(cells)} cells written to {name}")
