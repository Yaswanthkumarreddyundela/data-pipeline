"""
Main Pipeline Orchestrator
Coordinates ingestion, cleaning, and storage operations
"""

import yaml
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import json

from ingestion import DataIngestionManager
from cleaning import DataCleaner, DataQualityReporter
from storage import DatabaseManager, MetadataManager

# Configure logging
def setup_logging(log_level: str = 'INFO', log_file: Optional[str] = None):
    """Setup logging configuration"""
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if log_file:
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format=log_format,
        handlers=handlers
    )


class DataPipeline:
    """Main data pipeline orchestrator"""
    
    def __init__(self, config_path: str):
        """Initialize pipeline with configuration"""
        self.config_path = config_path
        self.config = self._load_config()
        
        # Setup logging
        pipeline_config = self.config.get('pipeline', {})
        log_level = pipeline_config.get('log_level', 'INFO')
        log_file = f"logs/{pipeline_config.get('name', 'pipeline')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        setup_logging(log_level, log_file)
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initializing pipeline: {pipeline_config.get('name')}")
        
        # Initialize components
        self.ingestion_manager = DataIngestionManager(self.config)
        self.data_cleaner = DataCleaner(self.config)
        self.db_manager = DatabaseManager(self.config)
        self.metadata_manager = MetadataManager(self.db_manager)
        
        # Tracking
        self.ingested_data: Dict = {}
        self.cleaned_data: Dict = {}
        self.quality_reports: Dict = {}
        self.errors: List[str] = []
        
    def _load_config(self) -> Dict:
        """Load configuration from YAML file"""
        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
        return config
    
    def run(self) -> bool:
        """Execute the complete pipeline"""
        self.logger.info("=" * 80)
        self.logger.info("STARTING DATA PIPELINE EXECUTION")
        self.logger.info("=" * 80)
        
        start_time = datetime.now()
        success = True
        
        try:
            # Step 1: Data Ingestion
            self.logger.info("STEP 1: Data Ingestion")
            self.logger.info("-" * 80)
            self.ingested_data = self.ingestion_manager.ingest_all()
            
            if not self.ingested_data:
                self.logger.error("No data was ingested. Pipeline stopped.")
                return False
            
            total_ingested = sum(len(df) for df in self.ingested_data.values())
            self.logger.info(f"Ingested {len(self.ingested_data)} datasets with {total_ingested} total rows")
            
            # Step 2: Data Cleaning
            self.logger.info("\nSTEP 2: Data Cleaning and Validation")
            self.logger.info("-" * 80)
            
            for table_name, df in self.ingested_data.items():
                try:
                    cleaned_df = self.data_cleaner.clean_dataset(df, table_name)
                    self.cleaned_data[table_name] = cleaned_df
                    
                    # Generate quality report
                    quality_report = DataQualityReporter.generate_report(cleaned_df, table_name)
                    self.quality_reports[table_name] = quality_report
                    
                except Exception as e:
                    error_msg = f"Error cleaning {table_name}: {str(e)}"
                    self.logger.error(error_msg)
                    self.errors.append(error_msg)
                    success = False
            
            total_cleaned = sum(len(df) for df in self.cleaned_data.values())
            self.logger.info(f"Cleaned {len(self.cleaned_data)} datasets with {total_cleaned} total rows")
            
            # Step 3: Data Storage
            self.logger.info("\nSTEP 3: Data Storage")
            self.logger.info("-" * 80)
            
            output_config = self.config.get('output', {})
            
            if output_config.get('save_to_database', True):
                for table_name, df in self.cleaned_data.items():
                    try:
                        self.db_manager.save_dataframe(df, table_name)
                    except Exception as e:
                        error_msg = f"Error saving {table_name} to database: {str(e)}"
                        self.logger.error(error_msg)
                        self.errors.append(error_msg)
                        success = False
            
            # Step 4: Export to CSV (if configured)
            if output_config.get('export_csv', False):
                self._export_to_csv(output_config.get('csv_export_path', 'data/processed/cleaned/'))
            
            # Step 5: Generate Reports
            self.logger.info("\nSTEP 4: Generating Reports")
            self.logger.info("-" * 80)
            self._generate_summary_report()
            
            if output_config.get('create_metadata', True):
                self._save_quality_reports()
            
            # Step 6: Log metadata
            pipeline_config = self.config.get('pipeline', {})
            run_id = self.metadata_manager.log_pipeline_run(
                pipeline_name=pipeline_config.get('name', 'unknown'),
                pipeline_version=pipeline_config.get('version', '1.0'),
                status='success' if success else 'partial_failure',
                tables_processed=list(self.cleaned_data.keys()),
                total_rows_ingested=total_ingested,
                total_rows_cleaned=total_cleaned,
                errors=self.errors,
                config=self.config
            )
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            self.logger.info("=" * 80)
            self.logger.info(f"PIPELINE EXECUTION COMPLETED (Run ID: {run_id})")
            self.logger.info(f"Status: {'SUCCESS' if success else 'COMPLETED WITH ERRORS'}")
            self.logger.info(f"Duration: {duration:.2f} seconds")
            self.logger.info(f"Tables processed: {len(self.cleaned_data)}")
            self.logger.info(f"Total rows: {total_ingested} → {total_cleaned}")
            if self.errors:
                self.logger.warning(f"Errors encountered: {len(self.errors)}")
            self.logger.info("=" * 80)
            
            return success
            
        except Exception as e:
            self.logger.error(f"Pipeline execution failed: {str(e)}", exc_info=True)
            return False
        
        finally:
            self.db_manager.close()
    
    def _export_to_csv(self, export_path: str):
        """Export cleaned data to CSV files"""
        export_dir = Path(export_path)
        export_dir.mkdir(parents=True, exist_ok=True)
        
        for table_name, df in self.cleaned_data.items():
            csv_path = export_dir / f"{table_name}_cleaned.csv"
            df.to_csv(csv_path, index=False)
            self.logger.info(f"Exported {table_name} to {csv_path}")
    
    def _generate_summary_report(self):
        """Generate and log summary statistics"""
        self.logger.info("\nData Quality Summary:")
        self.logger.info("-" * 80)
        
        for table_name, report in self.quality_reports.items():
            self.logger.info(f"\nTable: {table_name}")
            self.logger.info(f"  Rows: {report['total_rows']}")
            self.logger.info(f"  Columns: {report['total_columns']}")
            self.logger.info(f"  Duplicates: {report['duplicates']}")
            self.logger.info(f"  Memory: {report['memory_usage_mb']:.2f} MB")
            
            if report['missing_values']:
                self.logger.info("  Missing values:")
                for col, count in sorted(report['missing_values'].items(), key=lambda x: x[1], reverse=True)[:5]:
                    percentage = (count / report['total_rows']) * 100
                    self.logger.info(f"    {col}: {count} ({percentage:.1f}%)")
    
    def _save_quality_reports(self):
        """Save quality reports to database"""
        reports_data = []
        
        for table_name, report in self.quality_reports.items():
            reports_data.append({
                'table_name': table_name,
                'report_timestamp': datetime.now(),
                'total_rows': report['total_rows'],
                'total_columns': report['total_columns'],
                'duplicates': report['duplicates'],
                'memory_usage_mb': report['memory_usage_mb'],
                'report_json': json.dumps(report)
            })
        
        if reports_data:
            reports_df = pd.DataFrame(reports_data)
            self.db_manager.save_dataframe(reports_df, 'data_quality_reports', if_exists='append')
            self.logger.info(f"Saved quality reports for {len(reports_data)} tables")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Data Ingestion & Cleaning Pipeline')
    parser.add_argument(
        '--config',
        type=str,
        default='config/pipeline_config.yaml',
        help='Path to configuration file'
    )
    
    args = parser.parse_args()
    
    # Run pipeline
    pipeline = DataPipeline(args.config)
    success = pipeline.run()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
