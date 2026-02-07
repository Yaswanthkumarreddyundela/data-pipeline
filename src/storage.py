"""
Database Storage Module
Handles data persistence to SQLite and PostgreSQL databases
"""

import pandas as pd
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, Float, DateTime, Boolean, Text, inspect
from sqlalchemy.engine import Engine
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connections and operations"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.db_config = config.get('database', {})
        self.engine = self._create_engine()
        self.metadata = MetaData()
        
    def _create_engine(self) -> Engine:
        """Create database engine based on configuration"""
        db_type = self.db_config.get('type', 'sqlite')
        
        if db_type == 'sqlite':
            db_path = self.db_config.get('sqlite_path', 'data/processed/pipeline.db')
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
            connection_string = f'sqlite:///{db_path}'
            logger.info(f"Using SQLite database: {db_path}")
            
        elif db_type == 'postgresql':
            host = self.db_config.get('host', 'localhost')
            port = self.db_config.get('port', 5432)
            database = self.db_config.get('database', 'data_pipeline')
            user = self.db_config.get('user')
            password = self.db_config.get('password')
            
            if not user or not password:
                raise ValueError("PostgreSQL user and password must be provided")
            
            connection_string = f'postgresql://{user}:{password}@{host}:{port}/{database}'
            logger.info(f"Using PostgreSQL database: {host}:{port}/{database}")
            
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
        
        engine = create_engine(connection_string, echo=False)
        logger.info("Database engine created successfully")
        return engine
    
    def save_dataframe(
        self,
        df: pd.DataFrame,
        table_name: str,
        if_exists: str = 'replace'
    ) -> bool:
        """Save DataFrame to database table"""
        try:
            logger.info(f"Saving {len(df)} rows to table '{table_name}'")
            
            # Convert datetime columns to ensure compatibility
            for col in df.select_dtypes(include=['datetime64']).columns:
                df[col] = pd.to_datetime(df[col])
            
            # Save to database
            df.to_sql(
                name=table_name,
                con=self.engine,
                if_exists=if_exists,
                index=False,
                chunksize=1000
            )
            
            logger.info(f"Successfully saved data to table '{table_name}'")
            return True
            
        except Exception as e:
            logger.error(f"Error saving data to table '{table_name}': {str(e)}")
            return False
    
    def load_dataframe(self, table_name: str, query: Optional[str] = None) -> pd.DataFrame:
        """Load data from database table"""
        try:
            if query:
                logger.info(f"Loading data with custom query")
                df = pd.read_sql(query, self.engine)
            else:
                logger.info(f"Loading data from table '{table_name}'")
                df = pd.read_sql_table(table_name, self.engine)
            
            logger.info(f"Successfully loaded {len(df)} rows")
            return df
            
        except Exception as e:
            logger.error(f"Error loading data: {str(e)}")
            raise
    
    def get_table_info(self, table_name: str) -> Dict[str, Any]:
        """Get information about a table"""
        inspector = inspect(self.engine)
        
        if table_name not in inspector.get_table_names():
            return {'exists': False}
        
        columns = inspector.get_columns(table_name)
        row_count = pd.read_sql(f"SELECT COUNT(*) as count FROM {table_name}", self.engine).iloc[0]['count']
        
        return {
            'exists': True,
            'columns': [{'name': col['name'], 'type': str(col['type'])} for col in columns],
            'row_count': row_count
        }
    
    def list_tables(self) -> List[str]:
        """List all tables in database"""
        inspector = inspect(self.engine)
        return inspector.get_table_names()
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """Execute a custom SQL query"""
        try:
            logger.info(f"Executing query: {query[:100]}...")
            df = pd.read_sql(query, self.engine)
            logger.info(f"Query returned {len(df)} rows")
            return df
        except Exception as e:
            logger.error(f"Error executing query: {str(e)}")
            raise
    
    def create_indexes(self, table_name: str, columns: List[str]):
        """Create indexes on specified columns"""
        try:
            for col in columns:
                index_name = f"idx_{table_name}_{col}"
                query = f"CREATE INDEX IF NOT EXISTS {index_name} ON {table_name} ({col})"
                with self.engine.connect() as conn:
                    conn.execute(query)
                    conn.commit()
                logger.info(f"Created index on {table_name}.{col}")
        except Exception as e:
            logger.error(f"Error creating indexes: {str(e)}")
    
    def close(self):
        """Close database connection"""
        self.engine.dispose()
        logger.info("Database connection closed")


class MetadataManager:
    """Manages pipeline run metadata"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self._ensure_metadata_table()
    
    def _ensure_metadata_table(self):
        """Create metadata table if it doesn't exist"""
        query = """
        CREATE TABLE IF NOT EXISTS pipeline_metadata (
            run_id INTEGER PRIMARY KEY AUTOINCREMENT,
            pipeline_name TEXT,
            pipeline_version TEXT,
            run_timestamp TIMESTAMP,
            status TEXT,
            tables_processed TEXT,
            total_rows_ingested INTEGER,
            total_rows_cleaned INTEGER,
            errors TEXT,
            config_snapshot TEXT
        )
        """
        
        with self.db_manager.engine.connect() as conn:
            conn.execute(query)
            conn.commit()
    
    def log_pipeline_run(
        self,
        pipeline_name: str,
        pipeline_version: str,
        status: str,
        tables_processed: List[str],
        total_rows_ingested: int,
        total_rows_cleaned: int,
        errors: List[str],
        config: Dict
    ) -> int:
        """Log a pipeline run to metadata table"""
        
        metadata = pd.DataFrame([{
            'pipeline_name': pipeline_name,
            'pipeline_version': pipeline_version,
            'run_timestamp': datetime.now(),
            'status': status,
            'tables_processed': json.dumps(tables_processed),
            'total_rows_ingested': total_rows_ingested,
            'total_rows_cleaned': total_rows_cleaned,
            'errors': json.dumps(errors),
            'config_snapshot': json.dumps(config)
        }])
        
        metadata.to_sql('pipeline_metadata', self.db_manager.engine, if_exists='append', index=False)
        
        # Get the run_id
        result = pd.read_sql("SELECT MAX(run_id) as run_id FROM pipeline_metadata", self.db_manager.engine)
        run_id = result.iloc[0]['run_id']
        
        logger.info(f"Logged pipeline run with ID: {run_id}")
        return run_id
    
    def get_recent_runs(self, limit: int = 10) -> pd.DataFrame:
        """Get recent pipeline runs"""
        query = f"""
        SELECT run_id, pipeline_name, run_timestamp, status, 
               total_rows_ingested, total_rows_cleaned
        FROM pipeline_metadata
        ORDER BY run_timestamp DESC
        LIMIT {limit}
        """
        return pd.read_sql(query, self.db_manager.engine)
    
    def get_run_details(self, run_id: int) -> Dict:
        """Get detailed information about a specific run"""
        query = f"SELECT * FROM pipeline_metadata WHERE run_id = {run_id}"
        result = pd.read_sql(query, self.db_manager.engine)
        
        if len(result) == 0:
            return {}
        
        run = result.iloc[0].to_dict()
        
        # Parse JSON fields
        run['tables_processed'] = json.loads(run['tables_processed'])
        run['errors'] = json.loads(run['errors'])
        run['config_snapshot'] = json.loads(run['config_snapshot'])
        
        return run
