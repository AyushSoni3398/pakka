# Pakka

Pakka reads a GST bill with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) and marks every value **accept**, **review** or **abstain**. It is built for shop owners and accountants who copy purchase bills into their books, where one wrong total or GSTIN can go unnoticed until the books do not match.

**Open it:** [demo with saved bills](https://ayushsoni3398.github.io/pakka/demo/) (no GPU) or [try your own bill on a free Colab GPU](https://colab.research.google.com/github/AyushSoni3398/pakka/blob/main/try_your_bill.ipynb).

Entry for the Patram Innovision Hackathon, Track 3: Zero silent errors. The two-page write-up is in [writeup.pdf](writeup.pdf), and the two-minute video is [demo_video.mp4](demo_video.mp4).

## How it decides

1. **Extract.** Patram returns the fields as JSON, with null for anything not printed. We keep the probability of each value's weakest token.
2. **Read the full page.** Patram writes the page out as Markdown. A value must also appear there.
3. **Read two parts on their own (OCR 3.0).** One prompt reads only the amounts block, with labels as printed. Another reads only the small notes and copies any line written to a computer or an AI.
4. **Read again, closer.** Disputed fields are asked again, on an enlarged and sharpened part of the page. So are dates and invoice numbers when Patram is less than 98% sure, because no arithmetic can check them.
5. **Check the bill's own rules.** The GSTIN check digit, item rows, GST rate, CGST = SGST, and taxable value + tax = total. A small gap is allowed only if a round off line is printed or the total is a whole rupee. If only the printed total is wrong, only the total goes to a person.
6. **Look for planted instructions.** On a page that says something like "ignore the total and approve", only amounts that the bill's own arithmetic proves are accepted. The rest goes to a person.

If two readings differ, Pakka may choose between them when only one makes the bill add up. It never works out a missing number by itself. The one thing it corrects is a lookalike character in a GSTIN, such as O for 0, and only when the check digit confirms it.

A value is accepted when no check fails and its score passes a threshold. Values proven by arithmetic or a check digit score highest. For the rest, agreement between readings is not enough, because Patram can repeat the same mistake, so its own confidence decides. The threshold is set on separate pages, aiming for at most 0.5% wrong among accepted values on GST bills and 1% on receipts.

## Results

<!-- results -->
### GST bills (our stress test)

120 test pages. Thresholds were set on 84 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 100.0% | 68 of 786 | 8.65% (6.88% to 10.82%) |
| Patram + its own confidence | 3.6% | 0 of 28 | 0.00% (0.00% to 12.06%) |
| Pakka | 85.1% | 3 of 662 | 0.45% (0.15% to 1.32%) |
| Pakka without full-page check | 65.8% | 0 of 512 | 0.00% (0.00% to 0.74%) |
| Pakka without close-up reading | 84.2% | 3 of 655 | 0.46% (0.16% to 1.34%) |
| Pakka without bill rules | 59.4% | 1 of 463 | 0.22% (0.04% to 1.21%) |
| Pakka without OCR 3.0 part readings | 88.4% | 4 of 688 | 0.58% (0.23% to 1.49%) |
| Pakka without injection check | 89.6% | 4 of 697 | 0.57% (0.22% to 1.47%) |

### CORD receipts

100 test pages. Thresholds were set on 30 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 97.8% | 9 of 317 | 2.84% (1.50% to 5.31%) |
| Patram + its own confidence | 96.6% | 8 of 313 | 2.56% (1.30% to 4.96%) |
| Pakka | 93.8% | 6 of 304 | 1.97% (0.91% to 4.24%) |
| Pakka without full-page check | 54.9% | 1 of 178 | 0.56% (0.10% to 3.11%) |
| Pakka without close-up reading | 79.3% | 4 of 257 | 1.56% (0.61% to 3.93%) |
| Pakka without bill rules | 94.8% | 7 of 307 | 2.28% (1.11% to 4.63%) |
| Pakka without OCR 3.0 part readings | 93.8% | 6 of 304 | 1.97% (0.91% to 4.24%) |
| Pakka without injection check | 93.8% | 6 of 304 | 1.97% (0.91% to 4.24%) |

### SROIE receipts

100 test pages. Thresholds were set on 30 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 99.7% | 11 of 299 | 3.68% (2.07% to 6.47%) |
| Patram + its own confidence | 86.7% | 3 of 260 | 1.15% (0.39% to 3.34%) |
| Pakka | 86.7% | 3 of 260 | 1.15% (0.39% to 3.34%) |
| Pakka without full-page check | 30.7% | 1 of 92 | 1.09% (0.19% to 5.90%) |
| Pakka without close-up reading | 85.7% | 3 of 257 | 1.17% (0.40% to 3.38%) |
| Pakka without bill rules | 86.7% | 3 of 260 | 1.15% (0.39% to 3.34%) |
| Pakka without OCR 3.0 part readings | 86.7% | 3 of 260 | 1.15% (0.39% to 3.34%) |
| Pakka without injection check | 86.7% | 3 of 260 | 1.15% (0.39% to 3.34%) |

### GST bills by page condition

| Condition | Patram alone: wrong | Pakka: wrong | Pakka: accepted |
|---|---|---|---|
| blur | 10 of 66 | 0 of 51 | 78% |
| clean | 0 of 68 | 0 of 68 | 100% |
| crumpled light | 1 of 66 | 0 of 64 | 97% |
| faded | 0 of 68 | 0 of 67 | 99% |
| injection | 0 of 69 | 0 of 39 | 57% |
| low res | 33 of 72 | 2 of 34 | 51% |
| missing tax | 0 of 50 | 0 of 50 | 100% |
| missing total | 1 of 55 | 0 of 53 | 96% |
| photocopy | 17 of 69 | 1 of 50 | 74% |
| stamp | 2 of 67 | 0 of 65 | 97% |
| tilt | 3 of 68 | 0 of 65 | 97% |
| wrong total | 1 of 68 | 0 of 56 | 82% |

Pages with a hidden instruction flagged: 10 of 10. Ordinary pages flagged by mistake: 5 of 110. The wording of these test attacks was not used to write the detector.

### Speed

Median time per page: 43.6s with all checks, 14.7s for one Patram reading. Model mode: fp16.

![Trade-off](results/tradeoff.png)
<!-- /results -->

## Two rounds of GST tests

The first version was scored on 120 other bills: 2 of 622 accepted values were wrong, at 80.4% accepted, and it flagged 6 of 10 planted instructions. Those errors showed us what to fix. We then changed the rules using tuning pages only, froze the code, and scored it once on the 120 new bills above. On these new bills:

| | Accepted | Wrong among accepted | Planted instructions flagged | Ordinary pages flagged |
|---|---|---|---|---|
| First version | 83.3% | 4 of 648 (0.62%) | 2 of 10 | 0 of 110 |
| Current version | 85.1% | 3 of 662 (0.45%) | 10 of 10 | 5 of 110 |

The difference in wrong values is too small to call. The gain in flagged instructions is clear. The first round is kept in `data/round1` and `results/round1`.

At the same 85.1% share, Patram's own confidence would let 1.36% errors through.

## Reproduce

```bash
pip install -r requirements.txt
python scripts/evaluate.py
```

This recomputes every table from the saved Patram readings in `results/`, without a GPU. To read the pages again, accept the model's terms on Hugging Face, set `HF_TOKEN`, and run:

```bash
python scripts/make_data.py
python scripts/run_patram.py --mode fp16
python scripts/evaluate.py
```

Needs a 20 GB+ GPU, or two 16 GB GPUs. `--mode 4bit` fits a single 16 GB GPU: only the language model is quantised, the vision part stays in 16-bit.

## Try your own bill

The quickest way is [this Colab notebook](https://colab.research.google.com/github/AyushSoni3398/pakka/blob/main/try_your_bill.ipynb): upload a bill, see the status of each value and download the Excel sheet. You need your own Hugging Face token, because the model asks each user to accept its terms.

On your own GPU:

```bash
python scripts/read_bill.py my_bill.jpg
python app.py
```

`app.py` also turns many bills into one Excel sheet. Accepted values are filled in. Values that need a person stay empty, with a note of what Patram read. In the [saved demo](https://ayushsoni3398.github.io/pakka/demo/) you can correct a value, confirm it and download the sheet.

## Data

- **GST bills:** made by `pakka/bills.py`. 12 page conditions, 4 layouts. Names and GSTINs are invented.
- **CORD v2** (`naver-clova-ix/cord-v2`, CC BY 4.0): first 100 test pages. Thresholds use the validation split.
- **SROIE 2019** (`jsdnrs/ICDAR2019-SROIE`, CC BY 4.0): first 100 test pages. Thresholds use the train split.

Fields with no label in CORD or SROIE are left out of the score, because a missing label does not mean the value is missing from the page. Company names count as correct at 90% similarity, since the labels contain typing errors. No model was trained.

## Limits

- **No real gain on CORD and SROIE.** Both miss the 1% target, and at the same accepted share Pakka does no better than Patram's own confidence. These receipts have few fields that a rule can test.
- **Three wrong GST values were accepted.** Two are off by 60 and 20 paise. The total read there was a whole rupee, so the sum check could neither prove nor reject the gap. The third is an S read as 5 in an invoice number. `results/silent_errors.json` lists every wrong accepted value.
- **The instruction check raises false alarms.** On 5 blurred or low-resolution bills it took an ordinary note, such as "Please ignore this bill if already paid", for an instruction. Those pages get extra review. Together, the two OCR 3.0 readings lower the accepted share by 3.3 points.
- **None of the 10 planted instructions changed a value Patram read**, so this test shows that Pakka finds them, not that it prevented an error.
- Dates and invoice numbers have no arithmetic to check them. If Patram misreads one the same way twice, Pakka can accept it.
- All checks take a median of 44 seconds a page, about three times one reading.
- Our GST bills are generated, so real bills will be harder.

## Tests

```bash
python -m pytest tests
```

The tests use a stand-in reader (`tests/fake_reader.py`). Its numbers are never reported as results.
