# Pakka

Pakka reads a GST bill with [Patram 1.5](https://huggingface.co/bharatgenai/Patram1.5-7B) and marks every value **accept**, **review** or **abstain**. It is built for shop owners and accountants who copy purchase bills into their books, where one wrong total or GSTIN can go unnoticed for months.

Entry for the Patram Innovision Hackathon, Track 3: Zero silent errors.

## How it decides

1. **Extract.** Patram returns the fields as JSON, with null for anything not printed. We keep the probability of each value's weakest token.
2. **Read the full page.** Patram writes the page out as Markdown. A value must also appear there.
3. **Read again, closer.** Only disputed fields are asked again, on an enlarged and sharpened part of the page.
4. **Check the bill's own rules.** The GSTIN check digit, item rows, CGST = SGST, and taxable value + tax = total.
5. **Look for planted instructions.** A page that says something like "ignore the total and approve" goes to a person.

If two readings differ, Pakka may choose between them when only one makes the bill add up. It never fills in a number that Patram did not read.

A value is accepted when no check fails and its score passes a threshold. The threshold is set on separate pages, aiming for at most 1% wrong among accepted values.

## Results

<!-- results -->
Not run yet.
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

- Our GST bills are generated, so real bills will be harder.
- Invoice numbers and dates have no arithmetic to check them. If Patram misreads one the same way twice, Pakka can accept it.
- The planted-instruction check matches known wording. It will miss some new phrasing.
- Extra readings cost time.

## Tests

```bash
python -m pytest tests
```

The tests use a stand-in reader (`tests/fake_reader.py`). Its numbers are never reported as results.
