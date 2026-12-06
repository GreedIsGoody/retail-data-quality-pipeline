# Automated E-Commerce Data Quality & Cleaning Pipeline

An automated Data Quality (DQ) and preprocessing pipeline built with **Python (`pandas`)** for the **Online Retail II** dataset (1M+ transactions). The project combines exploratory anomaly auditing (`analysis.ipynb`) with a production-style cleaning script (`cleaner.py`) implementing the **Quarantine Pattern**.

## Business Problem
Raw e-commerce transaction logs often contain silent data quality issues—duplicate rows, non-product service charges, operational warehouse notes, invalid pricing, and extreme outliers—that distort revenue reporting and customer metrics. Simply dropping rows (`dropna()`) risks losing valid business events like guest checkouts or legitimate product returns.

## Key Features & Data Quality Rules
* **Deduplication & Standardization:** Removes exact duplicates (`34,335` rows), normalizes country names (e.g., `EIRE` → `Ireland`, `RSA` → `South Africa`) with fuzzy typo matching (`difflib`), and preserves guest checkouts by mapping missing `Customer ID` values to `"Guest"`.
* **Contextual Return Handling:** Distinguishes legitimate cancellations (`Invoice` starting with `'C'` and `Quantity < 0`) from data entry errors or unlogged write-offs.
* **Quarantine Pattern:** Routes invalid records (`11,908` rows) to `quarantine_retail.csv` with an explicit `rejection_reason` column instead of silently deleting them:
  * Non-product `StockCode` entries (`POST`, `DOT`, `M`, `BANK CHARGES`)
  * Lowercase operational notes in `Description` (`damaged`, `lost`, `?`)
  * Zero, negative, or sub-penny prices (`Price <= 0.01`)
  * Extreme statistical outliers (`> 99.9th percentile`)
* **Automated DQ Summary:** Generates a markdown audit report (`output/dq_report.md`) after every run.

## Pipeline Results (Before vs. After)
* **Initial Raw Records:** `1,067,371`
* **Exact Duplicates Removed:** `34,335` (3.2%)
* **Clean Records Exported:** `1,021,128` (95.7%)
* **Quarantined Records:** `11,908` (1.1%)

## Project Structure
```text
online-retail-analysis/
├── data/                    # Raw input CSV (ignored in git due to size)
├── output/
│   └── dq_report.md         # Automated Data Quality summary report
├── analysis.ipynb           # Exploratory Data Quality audit & outlier boxplots
├── cleaner.py               # Automated cleaning & quarantine pipeline
├── requirements.txt         # Project dependencies
└── README.md                # Project documentation
```

## How to Run
1. Place `online_retail_II.csv` inside the `data/` folder.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the cleaning pipeline:
   ```bash
   python cleaner.py
   ```
