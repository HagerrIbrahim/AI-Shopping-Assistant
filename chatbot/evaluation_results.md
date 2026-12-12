# AI Shopping Assistant - Model Benchmark Report

*Generated on: 2026-10-22 01:08:11*

## Leaderboard & Comparison

| Model | Overall Score | Schema Valid | Category Acc | Vague Acc | Filters F1 | Budget Acc | Arabic Acc | English Acc | Latency |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **mock-baseline** | **70.3%** | 100.0% | 75.0% | 100.0% | 69.8% | 12.5% | 100.0% | 100.0% | 0.00s |

> **Scoring Weights:** Overall Score = 20% Schema Validity + 25% Category Accuracy + 25% Filters F1 + 15% Budget Accuracy + 15% Language Accuracy.

## Model Details: `mock-baseline`

- **Total Samples Evaluated:** 16
- **Schema Validity:** 16/16 (100.0%)
- **Category Accuracy:** 12/16 (75.0%)
  - Vague Queries Accuracy: 12/12 (100.0%)
  - Specific Queries Accuracy: 0/4 (0.0%)
- **Filters Performance:** Precision=75.0%, Recall=67.7%, F1=69.8%
- **Budget Accuracy:** 2/16 (12.5%)
- **Language Robustness:**
  - Arabic: 6/6 (100.0%)
  - English: 7/7 (100.0%)
- **Average Latency:** 0.00 seconds/query

### Sample Divergences / Failed Cases (up to 5 shown):

- **[ID 1]** *"looking for a navy blazer for a job interview, max 3000 EGP"*
  - Category Match: False, Filters F1: 0.67, Budget Match: False
- **[ID 2]** *"Anker wireless noise cancelling headphones under 2000"*
  - Category Match: False, Filters F1: 0.00, Budget Match: False
- **[ID 3]** *"عايز كيلو أرز مصري أبيض من الضحى أقل من 50 جنيه"*
  - Category Match: False, Filters F1: 0.00, Budget Match: False
- **[ID 4]** *"عايز كوتشي أسود size 42 for everyday use under 1500 EGP"*
  - Category Match: False, Filters F1: 0.50, Budget Match: False
- **[ID 5]** *"I'm preparing for a graduation dinner with a budget of 3000 EGP."*
  - Category Match: True, Filters F1: 1.00, Budget Match: False

