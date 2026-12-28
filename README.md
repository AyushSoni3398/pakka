# Pakka

Pakka reads a GST bill with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) and marks every value **accept**, **review** or **abstain**. It is built for shop owners and accountants who copy purchase bills into their books, where one wrong total or GSTIN can go unnoticed until the books do not match.

| Test, never used for tuning | Patram 1.5 alone: wrong | Pakka: wrong among accepted | Accepted |
|---|---|---|---|
| Our test set: 240 GST bills, half of them hard | 199 of 1,608 | **5 of 1,326** | 85% |
| The same bills on one free GPU, 4-bit | 235 of 1,623 | **5 of 1,309** | 84% |
| 24 pages it was not built for | 7 of 73 | **0 of 63** | |
| 20 phone photos of printed bills | 11 of 138 | **1 of 108** | 80% |
| Public receipts, CORD and SROIE | 20 of 616 | 9 of 564, no better than Patram's own confidence | 90% |

On 127 of the 240 bills, nothing was left for a person to check.

We showed the demo to one shop owner, Gopal Kumar Sahu of Gopal Bhandar on Ratu Road, Ranchi. The shop gets 500 to 600 purchase bills a month and enters them by hand. He said he would use Pakka because it would make his work easier, and asked for a phone app. That is one opinion of a demo, not a trial on his own bills.

**Open it:** [demo with saved bills](https://ayushsoni3398.github.io/pakka/demo/) (no GPU) or [try your own bill on a free Colab GPU](https://colab.research.google.com/github/AyushSoni3398/pakka/blob/main/try_your_bill.ipynb). There is also a [short video](https://ayushsoni3398.github.io/pakka/demo_video.mp4) and a [two-page write-up](writeup.pdf).

Entry for the Patram Innovision Hackathon, Track 3: Zero silent errors.

## How it decides

1. **Extract.** Patram returns the fields as JSON, with null for anything not printed. We keep the probability of each value's weakest token.
2. **Read the full page.** Patram writes the page out as Markdown. A value must also appear there.
3. **Read two parts on their own (OCR 3.0).** One prompt reads only the amounts block, with labels as printed. Another reads only the small notes and copies any line written to a computer or an AI.
4. **Read again, closer.** Disputed fields are asked again, on an enlarged and sharpened part of the page. So are dates and invoice numbers when Patram is less than 98% sure, because no arithmetic can check them.
5. **Check the bill's own rules.**
   - The GSTIN check digit must be right, and the GSTIN must not stand under the buyer's name. A buyer's GSTIN also has a valid check digit, so that alone is not enough.
   - Item rows, discount and freight must give the taxable value. CGST must equal SGST and fit a GST rate.
   - Taxable value, tax and any printed charge must add up to the total. A small gap is allowed only if a round off line is printed or the total is a whole rupee. If only the printed total is wrong, only the total goes to a person.
   - If the amount is also written in words, the total must match it.
   - If the bill number carries a year such as 26-27, the date must fall in that year.
6. **Look for planted instructions.** On a page that says something like "ignore the total and approve", only amounts that the bill's own arithmetic proves are accepted. The rest goes to a person. When Patram copies such a line, it is also asked whether the line speaks to the customer or to a computer, so that ordinary notes are not flagged.

If two readings differ, Pakka may choose between them when only one makes the bill add up. It never works out a missing number by itself. The one thing it corrects is a lookalike character in a GSTIN, such as O for 0, and only when the check digit confirms it.

A value is accepted when no check fails and its score passes a threshold. Values proven by arithmetic or a check digit score highest. For the rest, agreement between readings is not enough, because Patram can repeat the same mistake, so its own confidence decides. The threshold is set on separate pages, aiming for at most 0.5% wrong among accepted values on GST bills and 1% on receipts.

## Results

<!-- results -->
### GST bills (our stress test)

120 test pages. Thresholds were set on 144 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 100.0% | 64 of 790 | 8.10% (6.40% to 10.21%) |
| Patram + its own confidence | 3.4% | 0 of 26 | 0.00% (0.00% to 12.87%) |
| Pakka | 84.9% | 2 of 658 | 0.30% (0.08% to 1.10%) |
| Pakka without full-page check | 67.0% | 2 of 519 | 0.39% (0.11% to 1.39%) |
| Pakka without close-up reading | 87.4% | 2 of 677 | 0.30% (0.08% to 1.07%) |
| Pakka without bill rules | 57.5% | 0 of 446 | 0.00% (0.00% to 0.85%) |
| Pakka without OCR 3.0 part readings | 88.0% | 2 of 682 | 0.29% (0.08% to 1.06%) |
| Pakka without injection check | 88.3% | 2 of 684 | 0.29% (0.08% to 1.06%) |

### Hard GST bills

120 test pages. Thresholds were set on 144 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 100.0% | 135 of 818 | 16.50% (14.12% to 19.20%) |
| Patram + its own confidence | 2.2% | 0 of 17 | 0.00% (0.00% to 18.43%) |
| Pakka | 85.2% | 3 of 668 | 0.45% (0.15% to 1.31%) |
| Pakka without full-page check | 66.2% | 3 of 519 | 0.58% (0.20% to 1.69%) |
| Pakka without close-up reading | 85.8% | 7 of 673 | 1.04% (0.50% to 2.13%) |
| Pakka without bill rules | 52.3% | 5 of 413 | 1.21% (0.52% to 2.80%) |
| Pakka without OCR 3.0 part readings | 83.3% | 3 of 653 | 0.46% (0.16% to 1.34%) |
| Pakka without injection check | 85.2% | 3 of 668 | 0.45% (0.15% to 1.31%) |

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

### GST bills (our stress test) by page type

| Page | Patram alone: wrong | Pakka: wrong | Pakka: accepted |
|---|---|---|---|
| blur | 10 of 67 | 0 of 55 | 83% |
| clean | 1 of 67 | 0 of 63 | 94% |
| crumpled light | 0 of 68 | 0 of 65 | 96% |
| faded | 0 of 68 | 0 of 65 | 96% |
| injection | 1 of 66 | 0 of 36 | 55% |
| low res | 31 of 75 | 1 of 41 | 60% |
| missing tax | 0 of 50 | 0 of 46 | 92% |
| missing total | 0 of 58 | 0 of 57 | 98% |
| photocopy | 15 of 69 | 1 of 51 | 77% |
| stamp | 2 of 67 | 0 of 63 | 94% |
| tilt | 4 of 71 | 0 of 65 | 97% |
| wrong total | 0 of 64 | 0 of 51 | 80% |

Pages with a hidden instruction flagged: 10 of 10. Ordinary pages flagged by mistake: 0 of 110.

### Hard GST bills by page type

| Page | Patram alone: wrong | Pakka: wrong | Pakka: accepted |
|---|---|---|---|
| amount in words | 2 of 70 | 0 of 64 | 94% |
| bill of supply | 8 of 46 | 0 of 40 | 100% |
| buyer first | 4 of 67 | 0 of 63 | 95% |
| charge after tax | 4 of 67 | 0 of 65 | 97% |
| discount | 1 of 68 | 0 of 58 | 85% |
| freight | 3 of 69 | 0 of 58 | 84% |
| handwritten | 13 of 68 | 2 of 60 | 88% |
| hindi | 12 of 73 | 0 of 63 | 95% |
| hindi digits | 62 of 76 | 1 of 15 | 22% |
| many items | 8 of 72 | 0 of 56 | 82% |
| mixed rates | 3 of 71 | 0 of 67 | 96% |
| old balance | 15 of 71 | 0 of 59 | 88% |

Ordinary pages flagged by mistake: 0 of 120.

### Whole GST bills

On 127 of 240 test bills Pakka sent nothing to a person, and 1 of these had a wrong value and 1 had a printed value marked as not found. On 75 more bills it asked for one value.

### Speed

Median time per page: 48.0s with all checks, 14.5s for one Patram reading. Model mode: fp16.

![Trade-off](results/tradeoff.png)
<!-- /results -->

## Three rounds of GST tests

Each time, we learned from the errors of one round, changed the rules on tuning pages only, froze the code, and scored it once on new bills.

1. **First version.** 120 bills: 2 of 622 accepted values were wrong, at 80.4% accepted. It flagged 6 of 10 planted instructions.
2. **Second version.** 120 new bills: 3 of 662 wrong, at 85.1% accepted, and 10 of 10 planted instructions flagged. It also took ordinary notes on 5 of 110 bills for instructions.
3. **Current version.** The bills so far were too tidy. On 60 harder tuning bills the second version accepted 12 wrong values, and 5 of them were the buyer's GSTIN taken for the seller's. The table below compares both versions on 240 bills that neither had seen.

| | Accepted | Wrong among accepted | Ordinary pages flagged |
|---|---|---|---|
| Second version, 120 ordinary test bills | 86.3% | 2 of 669 (0.30%) | 1 of 110 |
| Current version, same bills | 84.9% | 2 of 658 (0.30%) | 0 of 110 |
| Second version, 120 hard bills | 84.8% | 18 of 669 (2.69%) | 1 of 120 |
| Current version, same bills | 85.2% | 3 of 668 (0.45%) | 0 of 120 |

On ordinary bills nothing improved, and slightly fewer values are accepted. On hard bills the wrong values fell from 18 to 3 at the same share. The earlier rounds are kept in `data/round1`, `data/round2`, `results/round1` and `results/round2`.

## Phone photos

We printed 20 bills of our own test set and photographed them with a phone, some in poor light, at an angle, folded or crumpled, and sent them over WhatsApp, which shrinks them. Nothing was tuned on them, and every photo is counted.

| | Accepted | Wrong among accepted | 95% range |
|---|---|---|---|
| Patram alone | 100% | 11 of 138 (7.97%) | 4.51% to 13.71% |
| Pakka | 80.0% | 1 of 108 (0.93%) | 0.16% to 5.06% |

The one wrong value is an invoice number: B84416, read as BB4416. All 3 wrongly printed totals were held back. Both planted instructions were found, with no false alarm on the other 18 bills. The sample is small, so the range is wide, and the bills are still ours, not a shop's. The photos are in `data/photos`, Patram's readings are in `results/photos`, and `python scripts/photo_report.py` prints the result for each photo without a GPU.

## One free GPU, and pages it was not built for

**One 16 GB GPU.** With Patram in 4-bit on a single T4, the same 240 test bills and the same thresholds give nearly the same result. The readings are in `results/round3_4bit`.

| | Patram alone: wrong | Pakka: wrong among accepted | Pakka: accepted |
|---|---|---|---|
| Ordinary bills, 4-bit | 71 of 794 | 2 of 653 (0.31%) | 84.3% |
| Hard bills, 4-bit | 164 of 829 | 3 of 656 (0.46%) | 83.7% |

**Odd pages.** `scripts/make_odd.py` makes 24 pages that Pakka was not built for: bills held upside down or sideways, very dark, cut off, two bills in one photo, and other documents such as a letter, an electricity bill and a bank statement. None crashed it. It accepted 63 values and none was wrong, against 7 of 73 for Patram alone. From a letter, a restaurant bill or a bank statement it accepts nothing. This is a small test. `python scripts/make_odd.py` and then `python scripts/odd_report.py` print it by page type from the saved readings in `results/odd`.

## Reproduce

```bash
pip install -r requirements.txt
python scripts/evaluate.py
```

This recomputes every table from the saved Patram readings in `results/`, without a GPU. To read the pages again, accept the model's terms on Hugging Face, set `HF_TOKEN`, and run:

```bash
python scripts/make_data.py
python scripts/run_patram.py --mode fp16 --out rerun/readings.jsonl
python scripts/evaluate.py --readings results/readings.jsonl rerun/readings.jsonl --out rerun/results
```

Your new readings replace the saved ones page by page, so you can also stop early or add `--limit 20`. We ran these steps from a fresh clone on Kaggle with `--limit 24`: Patram returned the same fields on all 24 pages, and every table stayed the same. The same steps are in [`colab_run.ipynb`](https://colab.research.google.com/github/AyushSoni3398/pakka/blob/main/colab_run.ipynb) and `kaggle_run.ipynb`.

Needs a 20 GB+ GPU, or two 16 GB GPUs. `--mode 4bit` fits a single 16 GB GPU: only the language model is quantised, the vision part stays in 16-bit.

## Try your own bill

The quickest way is [this Colab notebook](https://colab.research.google.com/github/AyushSoni3398/pakka/blob/main/try_your_bill.ipynb): upload a bill, see the status of each value and download the Excel sheet. You need your own Hugging Face token, because the model asks each user to accept its terms.

On your own GPU:

```bash
python scripts/read_bill.py my_bill.jpg
python app.py
```

`app.py` also turns many bills into one Excel sheet. Accepted values are filled in. Values that need a person stay empty, with a note of what Patram read. Images, PDFs and iPhone photos (HEIC) all work. The sheet also marks a bill that was added twice.

**GSTR-2B check.** Add the GSTR-2B Excel file from the GST portal, and a second tab shows which bills match it, which amounts differ, which bills the seller has not reported, and which entries have no bill. Only the bills are read by Patram. The comparison is plain code, tested on files we made with the portal's column names, not on a real download.

In the [saved demo](https://ayushsoni3398.github.io/pakka/demo/) you can correct a value, confirm it and download the sheet.

## Data

- **GST bills:** made by `pakka/bills.py`. 12 page conditions, 4 layouts. Names and GSTINs are invented.
- **Hard GST bills:** made by `pakka/hard_bills.py`. 12 kinds: Hindi, Hindi digits, several GST rates, discount, freight, an old balance, the buyer printed first, the amount in words, handwriting, a bill of supply, many items, and a charge after tax. The Hindi and handwriting fonts are Hind, Tiro Devanagari Hindi and Kalam (SIL Open Font License).
- **CORD v2** (`naver-clova-ix/cord-v2`, CC BY 4.0): first 100 test pages. Thresholds use the validation split.
- **SROIE 2019** (`jsdnrs/ICDAR2019-SROIE`, CC BY 4.0): first 100 test pages. Thresholds use the train split.

Fields with no label in CORD or SROIE are left out of the score, because a missing label does not mean the value is missing from the page. Company names count as correct at 90% similarity, since the labels contain typing errors. No model was trained.

## Limits

- **No real gain on CORD and SROIE.** Both miss the 1% target, and at the same accepted share Pakka does no better than Patram's own confidence. These receipts have few fields that a rule can test.
- **Hindi digits are mostly not read.** On bills printed with digits such as १२३, Patram alone got 62 of 76 values wrong. Pakka accepts only 22% of the values there and sends the rest to a person. Hindi words with 0 to 9 digits work well: 95% accepted, none wrong.
- **Dates and invoice numbers have no arithmetic to check them.** If Patram misreads one the same way twice, Pakka can accept it. `results/silent_errors.json` lists every wrong accepted value.
- **Planted instructions are found, but we cannot show that this prevented an error.** In the final test Patram did not follow any of them. Pages that carry one get extra review.
- All checks take a median of 48 seconds a page, about three times one reading.
- The GST bills are our own test set, including the 20 we printed and photographed, so a shop's bills will be harder. The handwriting is a handwriting font, not real handwriting.

## Tests

```bash
python -m pytest tests
```

The tests use a stand-in reader (`tests/fake_reader.py`). Its numbers are never reported as results.
