"""
Data Ingestion Module
Handles data ingestion from multiple sources: CSV, Excel, JSON APIs, and log files
"""

import pandas as pd
import requests
import re
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class DataSource(ABC):
    """Abstract base class for data sources"""
    
    @abstractmethod
    def ingest(self) -> pd.DataFrame:
        """Ingest data and return as DataFrame"""
        pass


class CSVSource(DataSource):
    """Ingest data from CSV files"""
    
    def __init__(self, file_path: str, encoding: str = 'utf-8', delimiter: str = ','):
        self.file_path = Path(file_path)
        self.encoding = encoding
        self.delimiter = delimiter
        
    def ingest(self) -> pd.DataFrame:
        """Read CSV file into DataFrame"""
        try:
            logger.info(f"Ingesting CSV file: {self.file_path}")
            df = pd.read_csv(
                self.file_path,
                encoding=self.encoding,
                delimiter=self.delimiter,
                low_memory=False
            )
            logger.info(f"Successfully ingested {len(df)} rows from {self.file_path.name}")
            return df
        except Exception as e:
            logger.error(f"Error ingesting CSV {self.file_path}: {str(e)}")
            raise


class ExcelSource(DataSource):
    """Ingest data from Excel files"""
    
    def __init__(self, file_path: str, sheet_name: Any = 0):
        self.file_path = Path(file_path)
        self.sheet_name = sheet_name
        
    def ingest(self) -> pd.DataFrame:
        """Read Excel file into DataFrame"""
        try:
            logger.info(f"Ingesting Excel file: {self.file_path}")
            df = pd.read_excel(
                self.file_path,
                sheet_name=self.sheet_name,
                engine='openpyxl'
            )
            logger.info(f"Successfully ingested {len(df)} rows from {self.file_path.name}")
            return df
        except Exception as e:
            logger.error(f"Error ingesting Excel {self.file_path}: {str(e)}")
            raise


class JSONAPISource(DataSource):
    """Ingest data from JSON API endpoints"""
    
    def __init__(
        self,
        url: str,
        method: str = 'GET',
        headers: Optional[Dict] = None,
        params: Optional[Dict] = None,
        timeout: int = 30,
        auth: Optional[Dict] = None
    ):
        self.url = url
        self.method = method.upper()
        self.headers = headers or {}
        self.params = params or {}
        self.timeout = timeout
        self.auth = auth
        
    def ingest(self) -> pd.DataFrame:
        """Fetch JSON data from API and convert to DataFrame"""
        try:
            logger.info(f"Fetching data from API: {self.url}")
            
            # Handle authentication
            auth_obj = None
            if self.auth:
                if self.auth.get('type') == 'bearer':
                    self.headers['Authorization'] = f"Bearer {self.auth.get('token')}"
                elif self.auth.get('type') == 'basic':
                    from requests.auth import HTTPBasicAuth
                    auth_obj = HTTPBasicAuth(self.auth.get('username'), self.auth.get('password'))
            
            # Make request
            response = requests.request(
                method=self.method,
                url=self.url,
                headers=self.headers,
                params=self.params,
                timeout=self.timeout,
                auth=auth_obj
            )
            response.raise_for_status()
            
            # Parse JSON
            data = response.json()
            
            # Convert to DataFrame
            if isinstance(data, list):
                df = pd.DataFrame(data)
            elif isinstance(data, dict):
                # Handle nested structures
                if 'data' in data:
                    df = pd.DataFrame(data['data'])
                elif 'results' in data:
                    df = pd.DataFrame(data['results'])
                else:
                    df = pd.DataFrame([data])
            else:
                raise ValueError(f"Unexpected JSON structure: {type(data)}")
            
            logger.info(f"Successfully ingested {len(df)} rows from API")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed for {self.url}: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error processing API response: {str(e)}")
            raise


class LogFileSource(DataSource):
    """Ingest and parse unstructured log files"""
    
    def __init__(self, file_path: str, pattern: Optional[str] = None):
        self.file_path = Path(file_path)
        self.pattern = pattern
        
    def ingest(self) -> pd.DataFrame:
        """Parse log file using regex pattern"""
        try:
            logger.info(f"Ingesting log file: {self.file_path}")
            
            with open(self.file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            if self.pattern:
                # Parse using provided pattern
                regex = re.compile(self.pattern)
                parsed_data = []
                
                for line_num, line in enumerate(lines, 1):
                    match = regex.search(line)
                    if match:
                        record = match.groupdict()
                        record['line_number'] = line_num
                        record['raw_line'] = line.strip()
                        parsed_data.append(record)
                
                if not parsed_data:
                    logger.warning(f"No lines matched pattern in {self.file_path}")
                    
                df = pd.DataFrame(parsed_data)
            else:
                # Simple line-by-line ingestion
                df = pd.DataFrame({
                    'line_number': range(1, len(lines) + 1),
                    'content': [line.strip() for line in lines]
                })
            
            logger.info(f"Successfully ingested {len(df)} log entries from {self.file_path.name}")
            return df
            
        except Exception as e:
            logger.error(f"Error ingesting log file {self.file_path}: {str(e)}")
            raise


class DataIngestionManager:
    """Manages ingestion from multiple data sources"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.ingested_data: Dict[str, pd.DataFrame] = {}
        
    def ingest_all(self) -> Dict[str, pd.DataFrame]:
        """Ingest data from all configured sources"""
        sources_config = self.config.get('sources', {})
        
        # Ingest CSV files
        if sources_config.get('csv_files', {}).get('enabled'):
            self._ingest_csv_files(sources_config['csv_files'])
        
        # Ingest Excel files
        if sources_config.get('excel_files', {}).get('enabled'):
            self._ingest_excel_files(sources_config['excel_files'])
        
        # Ingest from JSON APIs
        if sources_config.get('json_api', {}).get('enabled'):
            self._ingest_json_api(sources_config['json_api'])
        
        # Ingest log files
        if sources_config.get('log_files', {}).get('enabled'):
            self._ingest_log_files(sources_config['log_files'])
        
        return self.ingested_data
    
    def _ingest_csv_files(self, config: Dict):
        """Ingest all configured CSV files"""
        for file_path in config.get('paths', []):
            try:
                source = CSVSource(
                    file_path,
                    encoding=config.get('encoding', 'utf-8'),
                    delimiter=config.get('delimiter', ',')
                )
                df = source.ingest()
                table_name = Path(file_path).stem
                self.ingested_data[table_name] = df
            except Exception as e:
                logger.error(f"Failed to ingest CSV {file_path}: {str(e)}")
    
    def _ingest_excel_files(self, config: Dict):
        """Ingest all configured Excel files"""
        for file_path in config.get('paths', []):
            try:
                source = ExcelSource(
                    file_path,
                    sheet_name=config.get('sheet_name', 0)
                )
                df = source.ingest()
                table_name = Path(file_path).stem
                self.ingested_data[table_name] = df
            except Exception as e:
                logger.error(f"Failed to ingest Excel {file_path}: {str(e)}")
    
    def _ingest_json_api(self, config: Dict):
        """Ingest data from all configured API endpoints"""
        for endpoint in config.get('endpoints', []):
            try:
                source = JSONAPISource(
                    url=endpoint['url'],
                    method=endpoint.get('method', 'GET'),
                    headers=config.get('headers', {}),
                    timeout=endpoint.get('timeout', 30),
                    auth=config.get('auth')
                )
                df = source.ingest()
                table_name = endpoint.get('table_name', f"api_data_{len(self.ingested_data)}")
                self.ingested_data[table_name] = df
            except Exception as e:
                logger.error(f"Failed to ingest API {endpoint['url']}: {str(e)}")
    
    def _ingest_log_files(self, config: Dict):
        """Ingest all configured log files"""
        for file_path in config.get('paths', []):
            try:
                source = LogFileSource(
                    file_path,
                    pattern=config.get('pattern')
                )
                df = source.ingest()
                table_name = config.get('table_name', Path(file_path).stem)
                self.ingested_data[table_name] = df
            except Exception as e:
                logger.error(f"Failed to ingest log file {file_path}: {str(e)}")
