# 🔄 Lightweight Data Ingestion & Cleaning Pipeline

[![Python](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A production-ready, configuration-driven data pipeline for ingesting, cleaning, and storing messy data from multiple sources. Built with Python, Pandas, and SQLAlchemy.

![Pipeline Demo](https://img.shields.io/badge/demo-working-brightgreen)

## 🎯 Problem Statement

Every organization deals with messy internal data scattered across:
- 📊 CSV and Excel files with inconsistent formats
- 🌐 JSON APIs requiring authentication and parsing
- 📝 Unstructured log files needing pattern extraction
- 🔍 Missing values, duplicates, and invalid data

This pipeline solves all of that with a **reproducible, configurable, and extensible** solution.

## ✨ Features

### 🔌 Multi-Source Data Ingestion
- **CSV/Excel Files** - Handle various encodings, delimiters, and sheet selections
- **JSON APIs** - REST integration with Bearer/Basic authentication
- **Log Files** - Regex-based parsing for unstructured data
- **Extensible** - Abstract base class for custom data sources

### 🧹 Comprehensive Data Cleaning
- **Column Mapping** - Rename columns for consistency
- **Type Conversion** - Enforce proper data types (datetime, numeric, string)
- **Missing Values** - Multiple strategies (drop, fill, or flag)
- **Validation Engine** - Email, regex, numeric, required field checks
- **Transformations** - Lowercase, trim, remove special characters
- **Deduplication** - Intelligent duplicate detection and removal
- **Metadata Tracking** - Processing timestamps and data lineage

### 💾 Flexible Storage
- **SQLite** - Lightweight embedded database (default)
- **PostgreSQL** - Enterprise-grade relational database
- **CSV Export** - Export cleaned data to CSV files
- **Metadata Tables** - Track pipeline runs and data quality metrics

### 🔄 Reproducibility & Monitoring
- **YAML Configuration** - Version-controlled pipeline definitions
- **Detailed Logging** - Debug and audit trails
- **Config Snapshots** - Store configuration with each run
- **Quality Reports** - Track data quality metrics over time
- **Run History** - Query and analyze past executions

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/Yaswanthkumarreddyundela/data-pipeline.git
cd data-pipeline

# Install dependencies
pip install -r requirements.txt
```

### Run the Demo

```bash
# Run the standalone demo
python demo.py
```

Expected output:
```
================================================================================
LIGHTWEIGHT DATA INGESTION & CLEANING PIPELINE - DEMO
================================================================================

📥 STEP 1: Data Ingestion
--------------------------------------------------------------------------------
Ingesting customers.csv...
  ✓ Loaded 9 rows
Ingesting transactions.csv...
  ✓ Loaded 9 rows
Ingesting application.log...
  ✓ Parsed 10 log entries

✅ Total ingested: 28 rows across 3 datasets

🧹 STEP 2: Data Cleaning & Validation
--------------------------------------------------------------------------------
Cleaning customers...
  ✓ Renamed 5 columns
  ✓ Removed 1 duplicates
  ✓ Validated 8 emails
  ✓ Result: 8 clean rows
...
```

### Run with Configuration

```bash
cd src
python pipeline.py --config ../config/pipeline_config.yaml
```

## 📖 Documentation

### Configuration Example

Create a `pipeline_config.yaml` file:

```yaml
pipeline:
  name: "customer_data_pipeline"
  version: "1.0"
  log_level: "INFO"

database:
  type: "sqlite"
  sqlite_path: "data/processed/pipeline.db"

sources:
  csv_files:
    enabled: true
    paths:
      - "data/raw/customers.csv"
    encoding: "utf-8"
    delimiter: ","
  
  json_api:
    enabled: true
    endpoints:
      - url: "https://api.example.com/data"
        method: "GET"
        table_name: "api_data"
    headers:
      Authorization: "Bearer YOUR_TOKEN"

cleaning_rules:
  column_mappings:
    customers:
      "Customer ID": "customer_id"
      "Email Address": "email"
  
  validations:
    customers:
      email:
        type: "email"
        required: true
  
  transformations:
    customers:
      - column: "email"
        operation: "lowercase"
```

### Architecture

```
┌─────────────────┐
│  Data Sources   │
│  CSV │ API │Log │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Ingestion     │  Multiple adapters
│  (ingestion.py) │  Abstract base class
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Cleaning     │  Configurable rules
│  (cleaning.py)  │  Validation engine
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Storage      │  SQLite/PostgreSQL
│  (storage.py)   │  Metadata tracking
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│    Outputs      │
│ DB │ CSV │ Logs │
└─────────────────┘
```

## 📊 Usage Examples

### Basic Pipeline Execution

```python
from pipeline import DataPipeline

# Initialize and run pipeline
pipeline = DataPipeline('config/pipeline_config.yaml')
success = pipeline.run()
```

### Query Cleaned Data

```python
from storage import DatabaseManager
import yaml

# Load configuration
with open('config/pipeline_config.yaml') as f:
    config = yaml.safe_load(f)

# Query database
db = DatabaseManager(config)
customers = db.load_dataframe('customers')
print(customers.head())

# Custom SQL query
result = db.execute_query("""
    SELECT customer_id, COUNT(*) as transaction_count
    FROM transactions
    GROUP BY customer_id
""")
```

### Add Custom Data Source

```python
from ingestion import DataSource
import pandas as pd

class MongoDBSource(DataSource):
    def __init__(self, connection_string, collection):
        self.connection_string = connection_string
        self.collection = collection
    
    def ingest(self) -> pd.DataFrame:
        # Your MongoDB ingestion logic
        client = MongoClient(self.connection_string)
        data = list(client.db[self.collection].find())
        return pd.DataFrame(data)
```

## 🗂️ Project Structure

```
data-pipeline/
├── config/
│   └── pipeline_config.yaml      # Pipeline configuration
├── src/
│   ├── pipeline.py                # Main orchestrator
│   ├── ingestion.py               # Data source adapters
│   ├── cleaning.py                # Cleaning & validation
│   └── storage.py                 # Database operations
├── data/
│   ├── raw/                       # Input data
│   └── processed/                 # Cleaned outputs
│       ├── pipeline.db            # SQLite database
│       └── cleaned/               # CSV exports
├── examples/
│   └── run_example.py             # Usage examples
├── tests/
│   └── test_pipeline.py           # Unit tests
├── logs/                          # Execution logs
├── demo.py                        # Standalone demo
├── requirements.txt               # Dependencies
└── README.md                      # This file
```

## 🔧 Configuration Options

### Data Sources

| Source | Config Key | Options |
|--------|-----------|---------|
| CSV | `csv_files` | paths, encoding, delimiter |
| Excel | `excel_files` | paths, sheet_name |
| JSON API | `json_api` | url, method, headers, auth |
| Logs | `log_files` | paths, pattern |

### Cleaning Operations

| Operation | Description | Example |
|-----------|-------------|---------|
| `lowercase` | Convert to lowercase | `EMAIL@EXAMPLE.COM` → `email@example.com` |
| `trim` | Remove whitespace | `  text  ` → `text` |
| `remove_special_chars` | Remove non-alphanumeric | `555-123-4567` → `5551234567` |

### Validation Types

| Type | Description | Pattern |
|------|-------------|---------|
| `email` | Email format | `user@domain.com` |
| `regex` | Custom pattern | `^\+?[1-9]\d{1,14}$` |
| `numeric` | Must be numeric | `123.45` |
| `required` | Cannot be null/empty | Non-empty value |

## 📈 Data Quality Reports

The pipeline automatically generates quality reports:

```sql
-- View quality metrics
SELECT 
    table_name,
    total_rows,
    total_columns,
    duplicates,
    memory_mb
FROM data_quality_reports
ORDER BY report_timestamp DESC;

-- View pipeline run history
SELECT 
    run_id,
    pipeline_name,
    run_timestamp,
    status,
    total_rows_ingested,
    total_rows_cleaned
FROM pipeline_metadata
ORDER BY run_timestamp DESC;
```

## 🧪 Testing

```bash
# Run unit tests
cd tests
python -m pytest test_pipeline.py -v

# Run with coverage
python -m pytest test_pipeline.py --cov=src --cov-report=html
```

## 🛠️ Advanced Features

### Incremental Loading

```yaml
cleaning_rules:
  incremental:
    enabled: true
    timestamp_column: "created_date"
    bookmark_table: "pipeline_bookmarks"
```

### Custom Transformations

```python
# In cleaning.py
def custom_transform(value):
    # Your transformation logic
    return transformed_value
```

### Database Indexing

```python
db_manager.create_indexes('customers', ['customer_id', 'email'])
```

## 📋 Requirements

- Python 3.8+
- pandas >= 2.0.0
- numpy >= 1.24.0
- sqlalchemy >= 2.0.0
- pyyaml >= 6.0.0
- requests >= 2.31.0
- openpyxl >= 3.1.0 (for Excel support)
- psycopg2-binary >= 2.9.0 (for PostgreSQL)

## 🚨 Troubleshooting

### Common Issues

**Import Error: No module named 'pandas'**
```bash
pip install -r requirements.txt
```

**Database Connection Failed**
- Check PostgreSQL credentials in config
- Ensure database exists
- Verify network connectivity

**No Data Ingested**
- Verify file paths in configuration
- Check file permissions
- Review logs for error messages

**Memory Issues with Large Files**
```python
# Use chunking in ingestion
df = pd.read_csv(file_path, chunksize=10000)
```

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run pre-commit hooks
pre-commit install

# Run tests
pytest tests/ -v
```

## 📊 Performance

Benchmarks on sample datasets:

| Dataset Size | Rows | Processing Time | Memory Usage |
|-------------|------|-----------------|--------------|
| Small | 1K | < 1s | ~10 MB |
| Medium | 100K | ~5s | ~50 MB |
| Large | 1M | ~45s | ~500 MB |

## 🗺️ Roadmap

- [ ] Support for Parquet files
- [ ] Integration with Apache Kafka
- [ ] Web UI dashboard
- [ ] Data versioning with DVC
- [ ] Airflow/Prefect orchestration
- [ ] Data quality SLAs
- [ ] Anomaly detection
- [ ] Data catalog integration

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built with [Pandas](https://pandas.pydata.org/)
- Database abstraction via [SQLAlchemy](https://www.sqlalchemy.org/)
- Configuration management with [PyYAML](https://pyyaml.org/)

## 📞 Support

- **Documentation**: See [docs/](docs/) folder
- **Issues**: [GitHub Issues](https://github.com/yourusername/data-pipeline/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/data-pipeline/discussions)

## 📚 Related Projects

- [Great Expectations](https://github.com/great-expectations/great_expectations) - Data validation
- [Prefect](https://github.com/PrefectHQ/prefect) - Workflow orchestration
- [dbt](https://github.com/dbt-labs/dbt-core) - Data transformation

## 🌟 Star History

If you find this project useful, please consider giving it a star! ⭐

---

**Built with ❤️ for data engineers dealing with messy data**

[⬆ Back to top](#-lightweight-data-ingestion--cleaning-pipeline)
