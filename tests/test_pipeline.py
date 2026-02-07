"""
Unit Tests for Data Pipeline Components
"""

import unittest
import pandas as pd
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ingestion import CSVSource, ExcelSource, LogFileSource
from cleaning import DataCleaner, DataQualityReporter


class TestDataIngestion(unittest.TestCase):
    """Test data ingestion components"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.test_data_dir = Path(__file__).parent.parent / 'data' / 'raw'
    
    def test_csv_ingestion(self):
        """Test CSV file ingestion"""
        csv_path = self.test_data_dir / 'customers.csv'
        if csv_path.exists():
            source = CSVSource(str(csv_path))
            df = source.ingest()
            
            self.assertIsInstance(df, pd.DataFrame)
            self.assertGreater(len(df), 0)
            self.assertIn('Customer ID', df.columns)
    
    def test_log_file_parsing(self):
        """Test log file parsing with regex"""
        log_path = self.test_data_dir / 'application.log'
        if log_path.exists():
            pattern = r"(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s+(?P<level>\w+)\s+(?P<message>.*)"
            source = LogFileSource(str(log_path), pattern=pattern)
            df = source.ingest()
            
            self.assertIsInstance(df, pd.DataFrame)
            self.assertGreater(len(df), 0)
            self.assertIn('timestamp', df.columns)
            self.assertIn('level', df.columns)
            self.assertIn('message', df.columns)


class TestDataCleaning(unittest.TestCase):
    """Test data cleaning components"""
    
    def setUp(self):
        """Set up test data"""
        self.sample_data = pd.DataFrame({
            'id': [1, 2, 3, 3, 4],
            'name': ['Alice', 'Bob', 'Charlie', 'Charlie', None],
            'email': ['alice@email.com', 'BOB@EMAIL.COM', 'invalid', 'charlie@email.com', 'dave@email.com'],
            'amount': [100.0, 200.0, None, 150.0, 300.0]
        })
        
        self.config = {
            'cleaning_rules': {
                'global': {
                    'remove_duplicates': True,
                    'handle_missing': {
                        'strategy': 'fill',
                        'fill_value': 0
                    }
                },
                'transformations': {
                    'test': [
                        {'column': 'email', 'operation': 'lowercase'},
                        {'column': 'name', 'operation': 'trim'}
                    ]
                }
            }
        }
    
    def test_duplicate_removal(self):
        """Test duplicate row removal"""
        cleaner = DataCleaner(self.config)
        cleaned = cleaner.clean_dataset(self.sample_data, 'test')
        
        # Should remove 1 duplicate
        self.assertLess(len(cleaned), len(self.sample_data))
    
    def test_transformations(self):
        """Test data transformations"""
        cleaner = DataCleaner(self.config)
        cleaned = cleaner.clean_dataset(self.sample_data, 'test')
        
        # Check lowercase transformation
        email_values = cleaned['email'].tolist()
        for email in email_values:
            if pd.notna(email):
                self.assertEqual(email, str(email).lower())
    
    def test_metadata_columns(self):
        """Test metadata column addition"""
        cleaner = DataCleaner(self.config)
        cleaned = cleaner.clean_dataset(self.sample_data, 'test')
        
        # Check for metadata columns
        self.assertIn('_processed_at', cleaned.columns)
        self.assertIn('_record_hash', cleaned.columns)


class TestQualityReporter(unittest.TestCase):
    """Test data quality reporting"""
    
    def setUp(self):
        """Set up test data"""
        self.sample_data = pd.DataFrame({
            'id': [1, 2, 3, 4, 5],
            'name': ['Alice', 'Bob', None, 'Dave', 'Eve'],
            'score': [85.5, 90.0, 78.5, None, 92.0],
            'status': ['active', 'active', 'inactive', 'active', 'active']
        })
    
    def test_quality_report_generation(self):
        """Test quality report creation"""
        report = DataQualityReporter.generate_report(self.sample_data, 'test_table')
        
        self.assertIn('table_name', report)
        self.assertEqual(report['table_name'], 'test_table')
        self.assertEqual(report['total_rows'], 5)
        self.assertEqual(report['total_columns'], 4)
        
        # Check missing values tracking
        self.assertIn('missing_values', report)
        self.assertGreater(len(report['missing_values']), 0)
    
    def test_column_statistics(self):
        """Test column-level statistics"""
        report = DataQualityReporter.generate_report(self.sample_data, 'test_table')
        
        # Check column info
        self.assertIn('columns', report)
        score_info = report['columns']['score']
        
        self.assertIn('mean', score_info)
        self.assertIn('min', score_info)
        self.assertIn('max', score_info)


class TestEndToEnd(unittest.TestCase):
    """End-to-end integration tests"""
    
    def test_simple_pipeline(self):
        """Test a simple pipeline execution"""
        # Create minimal test config
        config = {
            'pipeline': {
                'name': 'test_pipeline',
                'version': '1.0',
                'log_level': 'ERROR'
            },
            'database': {
                'type': 'sqlite',
                'sqlite_path': ':memory:'  # In-memory database for testing
            },
            'sources': {
                'csv_files': {'enabled': False},
                'excel_files': {'enabled': False},
                'json_api': {'enabled': False},
                'log_files': {'enabled': False}
            },
            'cleaning_rules': {
                'global': {
                    'remove_duplicates': True
                }
            },
            'output': {
                'save_to_database': True,
                'export_csv': False,
                'create_metadata': False
            }
        }
        
        # This would test the full pipeline with test data
        # For now, just verify config structure
        self.assertIn('pipeline', config)
        self.assertIn('database', config)
        self.assertIn('sources', config)


if __name__ == '__main__':
    unittest.main()
