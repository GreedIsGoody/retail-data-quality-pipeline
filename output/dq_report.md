# Data Quality & Cleaning Summary Report

- **Initial rows:** 1,067,371
- **Exact duplicates removed:** 34,335
- **Clean rows exported:** 1,021,128 (95.7%)
- **Quarantined rows:** 11,908 (1.1%)
- **Outlier thresholds (99.9th pct):** |Quantity| <= 600, Price <= 218.07

## Quarantine Breakdown by Rule

| Rejection Reason | Affected Rows |
| :--- | :--- |
| Invalid or <= 0.01 price | 6,039 |
| Non-product StockCode | 5,980 |
| Missing critical fields | 4,275 |
| Invalid quantity/cancellation logic | 3,394 |
| Operational note in Description | 725 |