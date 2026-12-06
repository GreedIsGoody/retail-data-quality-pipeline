import re
import os 
import logging 
from difflib import get_close_matches 
import pandas as pd 

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

INPUT_PATH = "data/online_retail_II.csv"
OUTPUT_DIR = 'output'

COUNTRY_MAPPING = {
    "EIRE": "Ireland",
    "RSA": "South Africa",
    "USA": "United States",
    "Channel Islands": "United Kingdom",
}

STANDARD_COUNTRIES = [
    "United Kingdom", "France", "Australia", "Netherlands", "Germany",
    "Norway", "Ireland", "Switzerland", "Spain", "Poland", "Portugal",
    "Italy", "Belgium", "Lithuania", "Japan", "Iceland", "Denmark",
    "Cyprus", "Sweden", "Austria", "Israel", "Finland", "Bahrain",
    "Greece", "Hong Kong", "Singapore", "Lebanon", "United Arab Emirates",
    "Saudi Arabia", "Czech Republic", "Canada", "Brazil", "United States",
    "European Community", "Malta", "South Africa", "Nigeria", "Thailand",
    "Korea", "West Indies", "Unspecified",
]

def standardize_country(val:str) -> str:
    """Standardize known aliases and auto-correct minor types """
    if pd.isna(val):
        return 'Unspecified'
    cleaned = str(val).strip()
    if cleaned in COUNTRY_MAPPING:
        return COUNTRY_MAPPING[cleaned]
    if cleaned in STANDARD_COUNTRIES:
        return cleaned 
    matches = get_close_matches(cleaned, STANDARD_COUNTRIES, n=1, cutoff=0.8)
    return matches[0] if matches else cleaned 


def run_cleaning_pipeline(input_path:str) -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    logging.info(f"Loading raw dataset from {input_path}...")
    df = pd.read_csv(input_path)
    initial_rows = len(df)
    
    #drop exact duplicates 
    df = df.drop_duplicates().copy()
    duplicates_removed = initial_rows - len(df)
    logging.info(f"Removed {duplicates_removed:,} exact duplicate rows.")
    
    #Basic standartization & type casting
    df['Invoice'] = df['Invoice'].astype(str).str.strip()
    df['StockCode'] = df['StockCode'].astype(str).str.strip()
    df['Description'] = df['Description'].astype(str).str.strip()
    df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'], errors='coerce')
    df['Country'] = df['Country'].apply(standardize_country)
    df['Customer ID'] = (
        df['Customer ID']
        .dropna()
        .astype(int)
        .astype(str)
        .reindex(df.index, fill_value='Guest')
    )
    
    #Calculate dynamic 99.9th percentile thresholds for extreme outliers
    qty_upper_limit = df['Quantity'].abs().quantile(0.999)
    price_upper_limit = df['Price'].quantile(0.999)
    
    #Evaluate quarantine rules
    reasons = pd.Series('', index=df.index)
    
    def add_reason(mask: pd.Series, message: str) -> None:
        nonlocal reasons
        bool_mask = mask.fillna(False).astype(bool)
        reasons = reasons.where(~bool_mask, reasons + message + "; ")
        
    # Rule 1: Missing critical fields
    missing_mask = (
        df['Invoice'].isin(['', 'nan', 'None'])
        | df['StockCode'].isin(['', 'nan', 'None'])
        | df['Description'].isna()
        | (df['Description'] == '')
        | df['InvoiceDate'].isna()
    )
    add_reason(missing_mask, 'Missing critical fields')
    
    #Rule 2 Non-product StockCode (fees, postage, discounts)
    non_product_mask = ~df['StockCode'].str.match(r"^\d{5}[A-Za-z]*$")
    add_reason(non_product_mask, "Non-product StockCode")
    
    #Rule 3  Lowercase operational notes in Description
    op_notes_mask = df["Description"].fillna("").apply(lambda x: x.islower() if x else False)
    add_reason(op_notes_mask,  "Operational note in Description")
    
    #Rule 4 Contextual Quantity & Cancellation logic
    is_cancel = df['Invoice'].str.startswith('C')
    invalid_qty_mask = (~is_cancel & (df['Quantity'] <= 0 )) | (is_cancel & (df["Quantity"] >= 0))
    add_reason(invalid_qty_mask, 'Invalid quantity/cancellation logic')
    
    #Rule 5 Invalid or sub-penny Price
    invalid_price_mask = df['Price'].isna() | (df['Price'] <= 0.01)
    add_reason(invalid_price_mask, 'Invalid or <= 0.01 price')
    
    #Rule 6 Extreme statistical outliers (> 99.9th percentile)
    outlier_mask = (df['Quantity'].abs() > qty_upper_limit) | (df['Price'] > price_upper_limit)
    
    # Split into Clean and Quarantine datasets
    
    quarantine_mask = reasons != ''
    quarantine_df = df[quarantine_mask].copy()
    quarantine_df['rejection_reason'] = reasons[quarantine_mask].str.rstrip("; ")
    
    # clean df 
    clean_df = df[~quarantine_mask].copy()
    clean_df['is_return'] = clean_df['Invoice'].str.startswith('C')
    clean_df['TotalAmount'] = (clean_df['Quantity'] * clean_df['Price']).round(2)
    
    #Export outputs
    clean_path = os.path.join(OUTPUT_DIR,"clean_retail.csv")
    quarantine_path = os.path.join(OUTPUT_DIR, "quarantine_retail.csv")
    report_path = os.path.join(OUTPUT_DIR, "dq_report.md")
    
    clean_df.to_csv(clean_path, index=False)
    quarantine_df.to_csv(quarantine_path, index=False)
    
    #  Generate Data Quality summary report
    reasons_counts = (
        quarantine_df['rejection_reason']
        .str.split('; ')
        .explode()
        .value_counts()
    )
    report_lines = [
        "# Data Quality & Cleaning Summary Report",
        "",
        f"- **Initial rows:** {initial_rows:,}",
        f"- **Exact duplicates removed:** {duplicates_removed:,}",
        f"- **Clean rows exported:** {len(clean_df):,} ({len(clean_df)/initial_rows*100:.1f}%)",
        f"- **Quarantined rows:** {len(quarantine_df):,} ({len(quarantine_df)/initial_rows*100:.1f}%)",
        f"- **Outlier thresholds (99.9th pct):** |Quantity| <= {qty_upper_limit:.0f}, Price <= {price_upper_limit:.2f}",
        "",
        "## Quarantine Breakdown by Rule",
        "",
        "| Rejection Reason | Affected Rows |",
        "| :--- | :--- |",
    ]
    
    for reason, count in reasons_counts.items():
        report_lines.append(f"| {reason} | {count:,} |")
        
    with open(report_path,  'w', encoding='utf-8') as f:
        f.write('\n'.join(report_lines))
        
    logging.info(f"Pipeline finished! Clean: {len(clean_df):,} | Quarantined: {len(quarantine_df):,}")
    logging.info(f"Summary report saved to {report_path}")
    
if __name__ == "__main__":
    run_cleaning_pipeline(INPUT_PATH)