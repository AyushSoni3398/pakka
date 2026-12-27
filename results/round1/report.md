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
