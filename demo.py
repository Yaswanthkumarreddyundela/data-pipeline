#!/usr/bin/env python3
"""
Simplified Pipeline Demo
Works with just pandas and numpy - no external dependencies
"""

import pandas as pd
import numpy as np
import sqlite3
import re
from pathlib import Path
from datetime import datetime
import json

# Setup
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / 'data'
RAW_DIR = DATA_DIR / 'raw'
PROCESSED_DIR = DATA_DIR / 'processed'
DB_PATH = PROCESSED_DIR / 'pipeline.db'

# Ensure directories exist
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 80)
print("LIGHTWEIGHT DATA INGESTION & CLEANING PIPELINE - DEMO")
print("=" * 80)

# ============================================================================
# STEP 1: DATA INGESTION
# ============================================================================
print("\n📥 STEP 1: Data Ingestion")
print("-" * 80)

ingested_data = {}

# Ingest CSV files
print("Ingesting customers.csv...")
customers_df = pd.read_csv(RAW_DIR / 'customers.csv')
print(f"  ✓ Loaded {len(customers_df)} rows")
ingested_data['customers'] = customers_df

print("Ingesting transactions.csv...")
transactions_df = pd.read_csv(RAW_DIR / 'transactions.csv')
print(f"  ✓ Loaded {len(transactions_df)} rows")
ingested_data['transactions'] = transactions_df

# Ingest log file
print("Ingesting application.log...")
log_pattern = r"(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+(?P<level>\w+)\s+(?P<message>.*)"
log_entries = []

with open(RAW_DIR / 'application.log', 'r') as f:
    for line_num, line in enumerate(f, 1):
        match = re.search(log_pattern, line)
        if match:
            entry = match.groupdict()
            entry['line_number'] = line_num
            log_entries.append(entry)

logs_df = pd.DataFrame(log_entries)
print(f"  ✓ Parsed {len(logs_df)} log entries")
ingested_data['application_logs'] = logs_df

total_ingested = sum(len(df) for df in ingested_data.values())
print(f"\n✅ Total ingested: {total_ingested} rows across {len(ingested_data)} datasets")

# ============================================================================
# STEP 2: DATA CLEANING
# ============================================================================
print("\n🧹 STEP 2: Data Cleaning & Validation")
print("-" * 80)

cleaned_data = {}

# Clean customers data
print("\nCleaning customers...")
customers_clean = customers_df.copy()

# Rename columns
customers_clean = customers_clean.rename(columns={
    'Customer ID': 'customer_id',
    'Full Name': 'full_name',
    'Email Address': 'email',
    'Phone': 'phone_number',
    'Status': 'status'
})

# Convert data types
customers_clean['customer_id'] = pd.to_numeric(customers_clean['customer_id'], errors='coerce').astype('Int64')
customers_clean['created_date'] = pd.to_datetime(customers_clean['created_date'], errors='coerce')

# Clean email - lowercase and trim
customers_clean['email'] = customers_clean['email'].str.lower().str.strip()

# Clean phone numbers - remove special chars
customers_clean['phone_number'] = customers_clean['phone_number'].astype(str).str.replace(r'[^0-9+]', '', regex=True)

# Validate email
email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
customers_clean['email_is_valid'] = customers_clean['email'].str.match(email_pattern, na=False)

# Handle missing values
customers_clean['phone_number'] = customers_clean['phone_number'].replace('nan', '')

# Remove duplicates
original_len = len(customers_clean)
customers_clean = customers_clean.drop_duplicates()
duplicates_removed = original_len - len(customers_clean)

# Add metadata
customers_clean['_processed_at'] = datetime.now()

print(f"  ✓ Renamed {5} columns")
print(f"  ✓ Removed {duplicates_removed} duplicates")
print(f"  ✓ Validated {len(customers_clean)} emails")
print(f"  ✓ Result: {len(customers_clean)} clean rows")

cleaned_data['customers'] = customers_clean

# Clean transactions data
print("\nCleaning transactions...")
transactions_clean = transactions_df.copy()

# Handle missing customer_id
transactions_clean['has_customer'] = transactions_clean['customer_id'].notna()

# Ensure amount is numeric
transactions_clean['amount'] = pd.to_numeric(transactions_clean['amount'], errors='coerce')

# Convert transaction_date
transactions_clean['transaction_date'] = pd.to_datetime(transactions_clean['transaction_date'], errors='coerce')

# Add metadata
transactions_clean['_processed_at'] = datetime.now()

print(f"  ✓ Cleaned {len(transactions_clean)} transactions")
print(f"  ✓ Missing customer_id: {(~transactions_clean['has_customer']).sum()}")

cleaned_data['transactions'] = transactions_clean

# Clean logs data
print("\nCleaning logs...")
logs_clean = logs_df.copy()
logs_clean['timestamp'] = pd.to_datetime(logs_clean['timestamp'])
logs_clean['_processed_at'] = datetime.now()
print(f"  ✓ Cleaned {len(logs_clean)} log entries")

cleaned_data['application_logs'] = logs_clean

total_cleaned = sum(len(df) for df in cleaned_data.values())
print(f"\n✅ Total cleaned: {total_cleaned} rows")

# ============================================================================
# STEP 3: DATA QUALITY REPORTING
# ============================================================================
print("\n📊 STEP 3: Data Quality Analysis")
print("-" * 80)

def analyze_dataframe(df, name):
    """Generate quality metrics"""
    report = {
        'table_name': name,
        'total_rows': len(df),
        'total_columns': len(df.columns),
        'memory_mb': df.memory_usage(deep=True).sum() / 1024**2,
        'missing_values': {},
        'data_types': df.dtypes.value_counts().to_dict()
    }
    
    # Find missing values
    for col in df.columns:
        missing_count = df[col].isnull().sum()
        if missing_count > 0:
            report['missing_values'][col] = {
                'count': int(missing_count),
                'percentage': float(missing_count / len(df) * 100)
            }
    
    # Convert data types to strings for JSON serialization
    report['data_types'] = {str(k): int(v) for k, v in df.dtypes.value_counts().items()}
    
    return report

quality_reports = {}

for table_name, df in cleaned_data.items():
    report = analyze_dataframe(df, table_name)
    quality_reports[table_name] = report
    
    print(f"\n{table_name}:")
    print(f"  Rows: {report['total_rows']}")
    print(f"  Columns: {report['total_columns']}")
    print(f"  Memory: {report['memory_mb']:.2f} MB")
    
    if report['missing_values']:
        print(f"  Missing values:")
        for col, info in list(report['missing_values'].items())[:3]:
            print(f"    - {col}: {info['count']} ({info['percentage']:.1f}%)")

# ============================================================================
# STEP 4: DATABASE STORAGE
# ============================================================================
print("\n💾 STEP 4: Saving to Database")
print("-" * 80)

# Create SQLite connection
conn = sqlite3.connect(DB_PATH)

# Save each table
for table_name, df in cleaned_data.items():
    df.to_sql(table_name, conn, if_exists='replace', index=False)
    print(f"  ✓ Saved {table_name} ({len(df)} rows)")

# Save quality reports
reports_df = pd.DataFrame([
    {
        'table_name': name,
        'report_timestamp': datetime.now(),
        'total_rows': report['total_rows'],
        'total_columns': report['total_columns'],
        'memory_mb': report['memory_mb'],
        'report_json': json.dumps(report)
    }
    for name, report in quality_reports.items()
])

reports_df.to_sql('data_quality_reports', conn, if_exists='replace', index=False)
print(f"  ✓ Saved quality reports")

# Save metadata
metadata_df = pd.DataFrame([{
    'run_id': 1,
    'pipeline_name': 'customer_data_ingestion',
    'run_timestamp': datetime.now(),
    'status': 'success',
    'total_rows_ingested': total_ingested,
    'total_rows_cleaned': total_cleaned,
    'tables_processed': json.dumps(list(cleaned_data.keys()))
}])

metadata_df.to_sql('pipeline_metadata', conn, if_exists='replace', index=False)
print(f"  ✓ Saved pipeline metadata")

print(f"\n✅ Database saved to: {DB_PATH}")

# ============================================================================
# STEP 5: EXPORT TO CSV
# ============================================================================
print("\n📤 STEP 5: Exporting Cleaned Data")
print("-" * 80)

export_dir = PROCESSED_DIR / 'cleaned'
export_dir.mkdir(exist_ok=True)

for table_name, df in cleaned_data.items():
    csv_path = export_dir / f"{table_name}_cleaned.csv"
    df.to_csv(csv_path, index=False)
    print(f"  ✓ Exported {table_name} to {csv_path.name}")

# ============================================================================
# STEP 6: SAMPLE QUERIES
# ============================================================================
print("\n🔍 STEP 6: Sample Data Analysis")
print("-" * 80)

# Query: Customer transaction summary
query = """
SELECT 
    c.customer_id,
    c.full_name,
    c.email,
    COUNT(t.transaction_id) as total_transactions,
    ROUND(SUM(t.amount), 2) as total_spent,
    ROUND(AVG(t.amount), 2) as avg_transaction
FROM customers c
LEFT JOIN transactions t ON c.customer_id = t.customer_id
GROUP BY c.customer_id, c.full_name, c.email
ORDER BY total_spent DESC
"""

print("\nCustomer Transaction Summary:")
result = pd.read_sql(query, conn)
print(result.to_string(index=False))

# Query: Log level distribution
query_logs = """
SELECT 
    level,
    COUNT(*) as count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM application_logs), 1) as percentage
FROM application_logs
GROUP BY level
ORDER BY count DESC
"""

print("\n\nLog Level Distribution:")
log_dist = pd.read_sql(query_logs, conn)
print(log_dist.to_string(index=False))

# Close connection
conn.close()

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 80)
print("✅ PIPELINE EXECUTION COMPLETED")
print("=" * 80)

print(f"""
Summary:
  • Ingested: {total_ingested} rows from 3 sources
  • Cleaned: {total_cleaned} rows
  • Removed: {total_ingested - total_cleaned} invalid/duplicate rows
  • Database: {DB_PATH}
  • Exports: {export_dir}

Next Steps:
  • Query database: sqlite3 {DB_PATH}
  • View cleaned data: ls {export_dir}
  • Check quality reports in data_quality_reports table
""")

print("=" * 80)
