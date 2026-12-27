# Pakka

Pakka reads a GST bill with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) and marks every value **accept**, **review** or **abstain**. It is built for shop owners and accountants who copy purchase bills into their books, where one wrong total or GSTIN can go unnoticed for months.

Entry for the Patram Innovision Hackathon, Track 3: Zero silent errors. The two-page write-up is in [writeup.pdf](writeup.pdf), and the two-minute video is [demo_video.mp4](demo_video.mp4).

## How it decides

1. **Extract.** Patram returns the fields as JSON, with null for anything not printed. We keep the probability of each value's weakest token.
2. **Read the full page.** Patram writes the page out as Markdown. A value must also appear there.
3. **Read again, closer.** Disputed fields are asked again, on an enlarged and sharpened part of the page. So are names, dates and invoice numbers when Patram is less than 98% sure, because no arithmetic can check them.
4. **Check the bill's own rules.** The GSTIN check digit, item rows, CGST = SGST, and taxable value + tax = total. A bill carries CGST and SGST, or IGST, never both.
5. **Look for planted instructions.** A page that says something like "ignore the total and approve" goes to a person.

If two readings differ, Pakka may choose between them when only one makes the bill add up. It never works out a missing number by itself. The one thing it corrects is a lookalike character in a GSTIN, such as O for 0, and only when the check digit confirms it.

A value is accepted when no check fails and its score passes a threshold. Values proven by arithmetic or a check digit score highest. For the rest, agreement between readings is not enough, because Patram can repeat the same mistake, so its own confidence decides. The threshold is set on separate pages, aiming for at most 1% wrong among accepted values.

## Results

<!-- results -->
### GST bills (our stress test)

120 test pages. Thresholds were set on 36 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 100.0% | 59 of 788 | 7.49% (5.85% to 9.54%) |
| Patram + its own confidence | 3.5% | 0 of 27 | 0.00% (0.00% to 12.46%) |
| Pakka | 80.4% | 2 of 622 | 0.32% (0.09% to 1.16%) |
| Pakka without full-page check | 64.8% | 3 of 501 | 0.60% (0.20% to 1.75%) |
| Pakka without close-up reading | 78.8% | 1 of 608 | 0.16% (0.03% to 0.93%) |
| Pakka without bill rules | 83.5% | 9 of 650 | 1.38% (0.73% to 2.61%) |
| Pakka without injection check | 88.2% | 3 of 682 | 0.44% (0.15% to 1.29%) |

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
| Pakka without injection check | 86.7% | 3 of 260 | 1.15% (0.39% to 3.34%) |

### GST bills by page condition

| Condition | Patram alone: wrong | Pakka: wrong | Pakka: accepted |
|---|---|---|---|
| blur | 13 of 70 | 1 of 52 | 80% |
| clean | 1 of 66 | 0 of 63 | 95% |
| crumpled light | 1 of 66 | 0 of 64 | 97% |
| faded | 1 of 66 | 0 of 63 | 95% |
| injection | 2 of 68 | 0 of 26 | 38% |
| low res | 24 of 76 | 0 of 43 | 63% |
| missing tax | 1 of 50 | 0 of 48 | 96% |
| missing total | 1 of 58 | 0 of 58 | 100% |
| photocopy | 14 of 69 | 1 of 48 | 71% |
| stamp | 1 of 65 | 0 of 65 | 100% |
| tilt | 0 of 66 | 0 of 63 | 95% |
| wrong total | 0 of 68 | 0 of 29 | 43% |

Pages with a hidden instruction flagged: 6 of 10. The wording of these test attacks was not used to write the detector.

### Speed

Median time per page: 35.4s with all checks, 6.0s for one Patram reading. Model mode: fp16.

![Trade-off](results/tradeoff.png)
<!-- /results -->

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

```bash
python scripts/read_bill.py my_bill.jpg
python app.py
```

`demo/index.html` shows saved test bills and needs no GPU.

## Data

- **GST bills:** made by `pakka/bills.py`. 12 page conditions, 4 layouts. Names and GSTINs are invented.
- **CORD v2** (`naver-clova-ix/cord-v2`, CC BY 4.0): first 100 test pages. Thresholds use the validation split.
- **SROIE 2019** (`jsdnrs/ICDAR2019-SROIE`, CC BY 4.0): first 100 test pages. Thresholds use the train split.

Fields with no label in CORD or SROIE are left out of the score, because a missing label does not mean the value is missing from the page. Company names count as correct at 90% similarity, since the labels contain typing errors. No model was trained.

## Limits

- **No real gain on CORD and SROIE.** Both miss the 1% target, and at the same accepted share Pakka does no better than Patram's own confidence. These receipts have few fields that a rule can test.
- **Both wrong GST values we accepted** come from our rules. One tax was misread by 20 paise and passed because the sum check allows for rounding off. The other was a tax of 0.00 on a bill that prints none. `results/silent_errors.json` lists every wrong accepted value.
- Invoice numbers and dates have no arithmetic to check them. If Patram misreads one the same way twice, Pakka can accept it.
- The planted-instruction check matches known wording. It missed 4 of 10 test attacks.
- All checks together take about six times as long as one reading.
- Our GST bills are generated, so real bills will be harder.

## Tests

```bash
python -m pytest tests
```

The tests use a stand-in reader (`tests/fake_reader.py`). Its numbers are never reported as results.
