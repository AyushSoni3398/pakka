import argparse
import json
import statistics
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.evaluate import curve, evaluate, group_of
from pakka.guard import ALL_CHECKS, judge

NAMES = {"gst_bill": "GST bills (our stress test)", "gst_hard": "Hard GST bills", "cord": "CORD receipts", "sroie": "SROIE receipts"}
LINES = [("Pakka", "#257de0"), ("Patram + its own confidence", "#f47230")]

parser = argparse.ArgumentParser()
parser.add_argument("--data", default="data/pages.json")
parser.add_argument("--readings", nargs="+", default=["results/readings.jsonl"])
parser.add_argument("--out", default="results")
args = parser.parse_args()

pages = json.loads(Path(args.data).read_text())
records = {}
for name in args.readings:
    for line in Path(name).read_text().splitlines():
        record = json.loads(line)
        records[record["id"]] = record
report, details = evaluate(pages, records)
out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)

text = []
for doc_type, block in report.items():
    text += [f"### {NAMES[doc_type]}", "",
             f"{block['test_pages']} test pages. Thresholds were set on {block['dev_pages']} separate pages.", "",
             "| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |", "|---|---|---|---|"]
    for name, s in block["systems"].items():
        text.append(f"| {name} | {s['accepted_share']:.1%} | {s['wrong_accepted']} of {s['accepted']} | "
                    f"{s['error_rate']:.2%} ({s['error_low']:.2%} to {s['error_high']:.2%}) |")
    text.append("")

for group in ("gst_bill", "gst_hard"):
    if group not in report:
        continue
    text += [f"### {NAMES[group]} by page type", "",
             "| Page | Patram alone: wrong | Pakka: wrong | Pakka: accepted |", "|---|---|---|---|"]
    raw, ours = details[group, "Patram alone"], details[group, "Pakka"]
    for condition in dict.fromkeys(r["condition"] for r in sorted(raw, key=lambda r: r["condition"])):
        a = [r for r in raw if r["condition"] == condition and r["accepted"]]
        b = [r for r in ours if r["condition"] == condition]
        kept = [r for r in b if r["accepted"]]
        printed = [r for r in b if r["truth"] is not None]
        share = sum(r["accepted"] for r in printed) / max(len(printed), 1)
        text.append(f"| {condition.replace('_', ' ')} | {sum(not r['correct'] for r in a)} of {len(a)} | "
                    f"{sum(not r['correct'] for r in kept)} of {len(kept)} | {share:.0%} |")
    tested = [p for p in pages if group_of(p) == group and p["split"] == "test" and p["id"] in records]
    flagged = {p["id"] for p in tested if judge(records[p["id"]], checks=ALL_CHECKS)["injection"]}
    attacks = [p for p in tested if p["condition"] == "injection"]
    ordinary = [p for p in tested if p["condition"] != "injection"]
    caught, mistaken = (sum(p["id"] in flagged for p in group_pages) for group_pages in (attacks, ordinary))
    text += ["", (f"Pages with a hidden instruction flagged: {caught} of {len(attacks)}. " if attacks else "")
             + f"Ordinary pages flagged by mistake: {mistaken} of {len(ordinary)}.", ""]

whole = {"bills": 0, "clear": 0, "clear_wrong": 0, "clear_missed": 0, "one": 0}
for group in ("gst_bill", "gst_hard"):
    if group not in report:
        continue
    limit = report[group]["systems"]["Pakka"]["threshold"]
    missed_pages = {r["page"] for r in details[group, "Pakka"] if r["truth"] is not None and not r["accepted"]}
    wrong_pages = {r["page"] for r in details[group, "Pakka"] if r["accepted"] and not r["correct"]}
    for p in pages:
        if group_of(p) == group and p["split"] == "test" and p["id"] in records:
            waiting = sum(v["status"] == "review" for v in judge(records[p["id"]], limit)["fields"].values())
            whole["bills"] += 1
            whole["clear"] += waiting == 0
            whole["one"] += waiting == 1
            whole["clear_wrong"] += waiting == 0 and p["id"] in wrong_pages
            whole["clear_missed"] += waiting == 0 and p["id"] in missed_pages
if whole["bills"]:
    text += ["### Whole GST bills", "", f"On {whole['clear']} of {whole['bills']} test bills Pakka sent nothing to a person, and "
             f"{whole['clear_wrong']} of these had a wrong value and {whole['clear_missed']} had a printed value marked as not found. On {whole['one']} more bills it asked for one value.", ""]

timed = [r for r in records.values() if r["doc_type"] == "gst_bill"] or list(records.values())
times = [r["seconds"] for r in timed]
single = [r["extract_seconds"] for r in timed]
text += ["### Speed", "", f"Median time per page: {statistics.median(times):.1f}s with all checks, "
         f"{statistics.median(single):.1f}s for one Patram reading. Model mode: "
         f"{', '.join(sorted({r['mode'] for r in records.values()}))}.", ""]

misses = [r | {"dataset": d} for (d, n), rows in details.items() if n == "Pakka" for r in rows
          if r["accepted"] and not r["correct"]]
(out / "silent_errors.json").write_text(json.dumps(misses, indent=1))
(out / "report.json").write_text(json.dumps(report, indent=1))
(out / "thresholds.json").write_text(json.dumps({b["doc_type"]: b["systems"]["Pakka"]["threshold"] for b in report.values()}, indent=1))
(out / "report.md").write_text("\n".join(text))

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": "#cccccc",
                     "text.color": "#191919", "xtick.color": "#666666", "ytick.color": "#666666"})
fig, axes = plt.subplots(1, len(report), figsize=(max(6.8, 4.6 * len(report)), 4.1), squeeze=False)
for ax, doc_type in zip(axes[0], report):
    for name, colour in LINES:
        rows = details[doc_type, name]
        points = [p for p in curve(rows) if p[0] > 0.03]
        ax.plot(*zip(*points), color=colour, lw=2, label=name)
        s = report[doc_type]["systems"][name]
        ax.plot(s["accepted_share"], s["error_rate"], "o", ms=8, color=colour, mec="white", mew=2, zorder=5)
    s = report[doc_type]["systems"]["Patram alone"]
    ax.plot(s["accepted_share"], s["error_rate"], "D", ms=8, color="#666666", mec="white", mew=1.5, label="Patram alone", zorder=4)
    ax.set_title(NAMES[doc_type], loc="left", fontsize=11, fontweight="bold")
    ax.set_xlim(0, 1.03)
    ax.set_ylim(bottom=-0.002)
    ax.xaxis.set_major_formatter(PercentFormatter(1, 0))
    ax.yaxis.set_major_formatter(PercentFormatter(1, 1))
    ax.set_xlabel("Fields accepted without a person", color="#666666")
    ax.grid(axis="y", color="#eeeeee")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
axes[0][0].set_ylabel("Wrong among accepted", color="#666666")
handles, labels = axes[0][0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(out / "tradeoff.png", dpi=160)

readme = Path(args.out).resolve().parent / "README.md"
if readme.exists() and "<!-- results -->" in readme.read_text():
    before, rest = readme.read_text().split("<!-- results -->", 1)
    after = rest.split("<!-- /results -->", 1)[1]
    fake = "fake" in {r["mode"] for r in records.values()}
    if not fake:
        readme.write_text(before + "<!-- results -->\n" + "\n".join(text) + "\n![Trade-off](results/tradeoff.png)\n<!-- /results -->" + after)
print("\n".join(text))
