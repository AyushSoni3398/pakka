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
