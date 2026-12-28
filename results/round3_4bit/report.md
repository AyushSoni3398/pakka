### GST bills (our stress test)

120 test pages. Thresholds were set on 144 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 100.0% | 71 of 794 | 8.94% (7.15% to 11.13%) |
| Patram + its own confidence | 1.2% | 0 of 9 | 0.00% (0.00% to 29.92%) |
| Pakka | 84.3% | 2 of 653 | 0.31% (0.08% to 1.11%) |
| Pakka without full-page check | 66.2% | 2 of 513 | 0.39% (0.11% to 1.41%) |
| Pakka without close-up reading | 86.2% | 2 of 668 | 0.30% (0.08% to 1.09%) |
| Pakka without bill rules | 55.1% | 0 of 427 | 0.00% (0.00% to 0.89%) |
| Pakka without OCR 3.0 part readings | 87.9% | 2 of 681 | 0.29% (0.08% to 1.06%) |
| Pakka without injection check | 88.1% | 2 of 683 | 0.29% (0.08% to 1.06%) |

### Hard GST bills

120 test pages. Thresholds were set on 144 separate pages.

| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |
|---|---|---|---|
| Patram alone | 100.0% | 164 of 829 | 19.78% (17.21% to 22.63%) |
| Patram + its own confidence | 0.3% | 0 of 2 | 0.00% (0.00% to 65.76%) |
| Pakka | 83.7% | 3 of 656 | 0.46% (0.16% to 1.34%) |
| Pakka without full-page check | 64.9% | 3 of 509 | 0.59% (0.20% to 1.72%) |
| Pakka without close-up reading | 84.3% | 5 of 661 | 0.76% (0.32% to 1.76%) |
| Pakka without bill rules | 49.0% | 9 of 387 | 2.33% (1.23% to 4.36%) |
| Pakka without OCR 3.0 part readings | 80.5% | 3 of 631 | 0.48% (0.16% to 1.39%) |
| Pakka without injection check | 83.7% | 3 of 656 | 0.46% (0.16% to 1.34%) |

### GST bills (our stress test) by page type

| Page | Patram alone: wrong | Pakka: wrong | Pakka: accepted |
|---|---|---|---|
| blur | 11 of 67 | 0 of 52 | 79% |
| clean | 1 of 67 | 0 of 64 | 96% |
| crumpled light | 0 of 68 | 0 of 66 | 97% |
| faded | 0 of 68 | 0 of 64 | 94% |
| injection | 0 of 66 | 0 of 36 | 55% |
| low res | 35 of 76 | 0 of 38 | 56% |
| missing tax | 0 of 50 | 0 of 47 | 94% |
| missing total | 0 of 58 | 0 of 56 | 97% |
| photocopy | 18 of 71 | 2 of 49 | 74% |
| stamp | 2 of 68 | 0 of 64 | 96% |
| tilt | 4 of 71 | 0 of 67 | 100% |
| wrong total | 0 of 64 | 0 of 50 | 78% |

Pages with a hidden instruction flagged: 10 of 10. Ordinary pages flagged by mistake: 0 of 110.

### Hard GST bills by page type

| Page | Patram alone: wrong | Pakka: wrong | Pakka: accepted |
|---|---|---|---|
| amount in words | 4 of 71 | 0 of 61 | 90% |
| bill of supply | 9 of 46 | 0 of 39 | 98% |
| buyer first | 6 of 69 | 0 of 63 | 95% |
| charge after tax | 5 of 67 | 0 of 64 | 96% |
| discount | 2 of 69 | 0 of 58 | 85% |
| freight | 3 of 69 | 0 of 58 | 84% |
| handwritten | 15 of 69 | 2 of 60 | 88% |
| hindi | 15 of 73 | 0 of 62 | 94% |
| hindi digits | 63 of 78 | 1 of 13 | 19% |
| many items | 14 of 74 | 0 of 58 | 85% |
| mixed rates | 13 of 73 | 0 of 62 | 89% |
| old balance | 15 of 71 | 0 of 58 | 87% |

Ordinary pages flagged by mistake: 0 of 120.

### Speed

Median time per page: 43.4s with all checks, 12.6s for one Patram reading. Model mode: 4bit, fp16.
