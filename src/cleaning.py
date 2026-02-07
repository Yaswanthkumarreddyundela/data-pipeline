"""
Data Cleaning Module
Handles validation, cleaning, and transformation of ingested data
"""

import pandas as pd
import numpy as np
import re
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class DataCleaner:
    """Handles data cleaning and validation operations"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.cleaning_rules = config.get('cleaning_rules', {})
        
    def clean_dataset(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Apply all cleaning operations to a dataset"""
        logger.info(f"Cleaning dataset: {table_name}")
        original_rows = len(df)
        
        # Create a copy to avoid modifying original
        df_cleaned = df.copy()
        
        # Apply column mappings (rename columns)
        df_cleaned = self._apply_column_mappings(df_cleaned, table_name)
        
        # Handle missing values
        df_cleaned = self._handle_missing_values(df_cleaned)
        
        # Apply data type conversions
        df_cleaned = self._apply_data_types(df_cleaned, table_name)
        
        # Apply transformations
        df_cleaned = self._apply_transformations(df_cleaned, table_name)
        
        # Validate data
        df_cleaned = self._validate_data(df_cleaned, table_name)
        
        # Remove duplicates (if configured)
        if self.cleaning_rules.get('global', {}).get('remove_duplicates', False):
            df_cleaned = self._remove_duplicates(df_cleaned)
        
        # Add metadata columns
        df_cleaned = self._add_metadata_columns(df_cleaned)
        
        rows_removed = original_rows - len(df_cleaned)
        logger.info(f"Cleaning complete for {table_name}: {rows_removed} rows removed, {len(df_cleaned)} rows remaining")
        
        return df_cleaned
    
    def _apply_column_mappings(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Rename columns based on configuration"""
        mappings = self.cleaning_rules.get('column_mappings', {}).get(table_name, {})
        
        if mappings:
            df = df.rename(columns=mappings)
            logger.debug(f"Applied column mappings for {table_name}: {list(mappings.keys())}")
        
        return df
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values based on strategy"""
        missing_config = self.cleaning_rules.get('global', {}).get('handle_missing', {})
        strategy = missing_config.get('strategy', 'flag')
        
        if strategy == 'drop':
            # Drop rows with any missing values
            original_len = len(df)
            df = df.dropna()
            logger.debug(f"Dropped {original_len - len(df)} rows with missing values")
            
        elif strategy == 'fill':
            # Fill missing values
            fill_value = missing_config.get('fill_value')
            if fill_value is not None:
                df = df.fillna(fill_value)
            else:
                # Fill with appropriate defaults by dtype
                for col in df.columns:
                    if df[col].dtype in ['float64', 'int64']:
                        df[col] = df[col].fillna(0)
                    elif df[col].dtype == 'object':
                        df[col] = df[col].fillna('')
            logger.debug("Filled missing values")
            
        elif strategy == 'flag':
            # Add flag columns for missing values
            for col in df.columns:
                if df[col].isnull().any():
                    df[f'{col}_is_missing'] = df[col].isnull()
            logger.debug("Added missing value flags")
        
        return df
    
    def _apply_data_types(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Convert columns to specified data types"""
        type_mappings = self.cleaning_rules.get('data_types', {}).get(table_name, {})
        
        for col, dtype in type_mappings.items():
            if col in df.columns:
                try:
                    if dtype == 'datetime64':
                        df[col] = pd.to_datetime(df[col], errors='coerce')
                    elif dtype == 'string':
                        df[col] = df[col].astype(str)
                    elif dtype in ['int64', 'float64', 'bool']:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                        if dtype == 'int64':
                            df[col] = df[col].fillna(0).astype('int64')
                        elif dtype == 'bool':
                            df[col] = df[col].astype('bool')
                    
                    logger.debug(f"Converted {col} to {dtype}")
                except Exception as e:
                    logger.warning(f"Could not convert {col} to {dtype}: {str(e)}")
        
        return df
    
    def _apply_transformations(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Apply custom transformations to columns"""
        transformations = self.cleaning_rules.get('transformations', {}).get(table_name, [])
        
        for transform in transformations:
            col = transform.get('column')
            operation = transform.get('operation')
            
            if col not in df.columns:
                logger.warning(f"Column {col} not found for transformation")
                continue
            
            try:
                if operation == 'lowercase':
                    df[col] = df[col].astype(str).str.lower()
                    
                elif operation == 'uppercase':
                    df[col] = df[col].astype(str).str.upper()
                    
                elif operation == 'trim':
                    df[col] = df[col].astype(str).str.strip()
                    
                elif operation == 'remove_special_chars':
                    df[col] = df[col].astype(str).str.replace(r'[^a-zA-Z0-9\s+]', '', regex=True)
                    
                elif operation == 'remove_whitespace':
                    df[col] = df[col].astype(str).str.replace(r'\s+', ' ', regex=True).str.strip()
                    
                logger.debug(f"Applied {operation} to {col}")
            except Exception as e:
                logger.warning(f"Error applying transformation {operation} to {col}: {str(e)}")
        
        return df
    
    def _validate_data(self, df: pd.DataFrame, table_name: str) -> pd.DataFrame:
        """Validate data based on rules and mark/remove invalid rows"""
        validations = self.cleaning_rules.get('validations', {}).get(table_name, {})
        
        # Create validation flags
        valid_mask = pd.Series([True] * len(df), index=df.index)
        
        for col, rules in validations.items():
            if col not in df.columns:
                continue
            
            col_valid = pd.Series([True] * len(df), index=df.index)
            
            # Required field check
            if rules.get('required', False):
                col_valid &= df[col].notna() & (df[col].astype(str).str.strip() != '')
            
            # Type-specific validations
            val_type = rules.get('type')
            
            if val_type == 'email':
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                col_valid &= df[col].astype(str).str.match(email_pattern, na=False)
                
            elif val_type == 'regex':
                pattern = rules.get('pattern')
                if pattern:
                    col_valid &= df[col].astype(str).str.match(pattern, na=False)
            
            elif val_type == 'numeric':
                col_valid &= pd.to_numeric(df[col], errors='coerce').notna()
            
            # Add validation flag column
            df[f'{col}_is_valid'] = col_valid
            valid_mask &= col_valid
        
        # Log validation results
        invalid_count = (~valid_mask).sum()
        if invalid_count > 0:
            logger.warning(f"Found {invalid_count} invalid rows in {table_name}")
            
            # Optionally remove invalid rows (can be configured)
            # For now, we keep them with flags
            df['_row_is_valid'] = valid_mask
        
        return df
    
    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Remove duplicate rows"""
        original_len = len(df)
        df = df.drop_duplicates()
        removed = original_len - len(df)
        
        if removed > 0:
            logger.info(f"Removed {removed} duplicate rows")
        
        return df
    
    def _add_metadata_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add metadata columns for tracking"""
        df['_processed_at'] = datetime.now()
        df['_record_hash'] = pd.util.hash_pandas_object(df, index=False)
        
        return df


class DataQualityReporter:
    """Generate data quality reports"""
    
    @staticmethod
    def generate_report(df: pd.DataFrame, table_name: str) -> Dict[str, Any]:
        """Generate comprehensive data quality report"""
        report = {
            'table_name': table_name,
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'memory_usage_mb': df.memory_usage(deep=True).sum() / 1024**2,
            'columns': {},
            'missing_values': {},
            'duplicates': 0,
            'data_types': {}
        }
        
        # Column-level statistics
        for col in df.columns:
            col_info = {
                'dtype': str(df[col].dtype),
                'missing_count': int(df[col].isnull().sum()),
                'missing_percentage': float(df[col].isnull().sum() / len(df) * 100),
                'unique_count': int(df[col].nunique())
            }
            
            # Add numeric statistics
            if pd.api.types.is_numeric_dtype(df[col]):
                col_info.update({
                    'min': float(df[col].min()) if not df[col].isnull().all() else None,
                    'max': float(df[col].max()) if not df[col].isnull().all() else None,
                    'mean': float(df[col].mean()) if not df[col].isnull().all() else None,
                    'median': float(df[col].median()) if not df[col].isnull().all() else None,
                })
            
            report['columns'][col] = col_info
            
            # Track missing values
            if col_info['missing_count'] > 0:
                report['missing_values'][col] = col_info['missing_count']
        
        # Count duplicates
        report['duplicates'] = int(df.duplicated().sum())
        
        # Data type summary
        report['data_types'] = df.dtypes.value_counts().to_dict()
        
        return report
