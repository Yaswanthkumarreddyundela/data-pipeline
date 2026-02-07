#!/usr/bin/env python3
"""
Example: Running the Data Pipeline
Demonstrates basic pipeline execution and querying results
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from pipeline import DataPipeline
from storage import DatabaseManager
import yaml


def run_example_pipeline():
    """Run the example pipeline with sample data"""
    print("=" * 80)
    print("EXAMPLE: Data Ingestion & Cleaning Pipeline")
    print("=" * 80)
    
    # Load configuration
    config_path = '../config/pipeline_config.yaml'
    
    print(f"\n1. Running pipeline with config: {config_path}")
    print("-" * 80)
    
    # Initialize and run pipeline
    pipeline = DataPipeline(config_path)
    success = pipeline.run()
    
    if not success:
        print("\n❌ Pipeline completed with errors. Check logs for details.")
        return
    
    print("\n✅ Pipeline completed successfully!")
    
    # Demonstrate querying the results
    print("\n2. Querying Results")
    print("-" * 80)
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    db = DatabaseManager(config)
    
    # List all tables
    print("\nAvailable tables:")
    tables = db.list_tables()
    for table in tables:
        print(f"  - {table}")
    
    # Query customers table
    if 'customers' in tables:
        print("\n3. Sample Data - Cleaned Customers")
        print("-" * 80)
        customers = db.load_dataframe('customers')
        print(customers[['customer_id', 'full_name', 'email', 'phone_number']].head())
        print(f"\nTotal customers: {len(customers)}")
    
    # Query transactions table
    if 'transactions' in tables:
        print("\n4. Sample Data - Transactions")
        print("-" * 80)
        transactions = db.load_dataframe('transactions')
        print(transactions[['transaction_id', 'customer_id', 'amount', 'category']].head())
        print(f"\nTotal transactions: {len(transactions)}")
    
    # Query application logs
    if 'application_logs' in tables:
        print("\n5. Sample Data - Application Logs")
        print("-" * 80)
        logs = db.load_dataframe('application_logs')
        print(logs[['timestamp', 'level', 'message']].head())
        print(f"\nTotal log entries: {len(logs)}")
    
    # Show metadata
    print("\n6. Pipeline Run Metadata")
    print("-" * 80)
    metadata = db.load_dataframe('pipeline_metadata')
    if len(metadata) > 0:
        latest_run = metadata.iloc[-1]
        print(f"Run ID: {latest_run['run_id']}")
        print(f"Pipeline: {latest_run['pipeline_name']} v{latest_run['pipeline_version']}")
        print(f"Status: {latest_run['status']}")
        print(f"Timestamp: {latest_run['run_timestamp']}")
        print(f"Rows Ingested: {latest_run['total_rows_ingested']}")
        print(f"Rows Cleaned: {latest_run['total_rows_cleaned']}")
    
    # Show quality reports
    print("\n7. Data Quality Report")
    print("-" * 80)
    if 'data_quality_reports' in tables:
        quality = db.load_dataframe('data_quality_reports')
        for _, row in quality.iterrows():
            print(f"\nTable: {row['table_name']}")
            print(f"  Rows: {row['total_rows']}")
            print(f"  Columns: {row['total_columns']}")
            print(f"  Duplicates: {row['duplicates']}")
            print(f"  Memory: {row['memory_usage_mb']:.2f} MB")
    
    # Example custom query
    print("\n8. Custom Query Example")
    print("-" * 80)
    if 'customers' in tables and 'transactions' in tables:
        query = """
        SELECT 
            c.customer_id,
            c.full_name,
            c.email,
            COUNT(t.transaction_id) as total_transactions,
            ROUND(SUM(t.amount), 2) as total_spent
        FROM customers c
        LEFT JOIN transactions t ON c.customer_id = t.customer_id
        GROUP BY c.customer_id, c.full_name, c.email
        ORDER BY total_spent DESC
        """
        
        result = db.execute_query(query)
        print("\nCustomer Transaction Summary:")
        print(result.to_string(index=False))
    
    db.close()
    
    print("\n" + "=" * 80)
    print("EXAMPLE COMPLETED")
    print("=" * 80)


if __name__ == '__main__':
    run_example_pipeline()
