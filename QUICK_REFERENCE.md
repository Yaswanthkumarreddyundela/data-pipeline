# Quick Reference Guide

## 🚀 Getting Started (5 minutes)

### 1. Installation
```bash
cd data-pipeline
pip install -r requirements.txt
```

### 2. Run Demo
```bash
python demo.py
```

### 3. Check Results
```bash
# View cleaned data
cat data/processed/cleaned/customers_cleaned.csv

# Query database (if sqlite3 installed)
sqlite3 data/processed/pipeline.db "SELECT * FROM customers LIMIT 5;"
```

## ⚙️ Configuration Cheat Sheet

### Enable/Disable Sources
```yaml
sources:
  csv_files:
    enabled: true  # Change to false to disable
    paths:
      - "path/to/file.csv"
```

### Column Mapping
```yaml
cleaning_rules:
  column_mappings:
    table_name:
      "Old Name": "new_name"
```

### Validation Rules
```yaml
cleaning_rules:
  validations:
    table_name:
      email:
        type: "email"
        required: true
```

### Transformations
```yaml
cleaning_rules:
  transformations:
    table_name:
      - column: "email"
        operation: "lowercase"
```

## 📝 Common Tasks

### Add New CSV Source
1. Place CSV in `data/raw/`
2. Add to config:
```yaml
sources:
  csv_files:
    paths:
      - "data/raw/newfile.csv"
```

### Change Database
For PostgreSQL:
```yaml
database:
  type: "postgresql"
  host: "localhost"
  port: 5432
  database: "mydb"
  user: "myuser"
  password: "mypass"
```

### Export to CSV
```yaml
output:
  export_csv: true
  csv_export_path: "data/processed/cleaned/"
```

## 🔧 Troubleshooting

### Import Errors
```bash
pip install -r requirements.txt --break-system-packages
```

### Missing Data
Check file paths in config match actual file locations.

### Database Errors
Ensure database exists (PostgreSQL) or directory is writable (SQLite).

## 📊 Query Examples

### Python
```python
from storage import DatabaseManager
import yaml

with open('config/pipeline_config.yaml') as f:
    config = yaml.safe_load(f)

db = DatabaseManager(config)
df = db.load_dataframe('customers')
print(df.head())
```

### SQL
```sql
-- Customer summary
SELECT customer_id, full_name, email
FROM customers
WHERE email_is_valid = 1;

-- Transaction totals
SELECT customer_id, SUM(amount) as total
FROM transactions
GROUP BY customer_id;

-- Pipeline runs
SELECT run_id, status, run_timestamp, total_rows_cleaned
FROM pipeline_metadata
ORDER BY run_timestamp DESC
LIMIT 5;
```

## 🎯 File Locations

| Item | Location |
|------|----------|
| Configuration | `config/pipeline_config.yaml` |
| Source Code | `src/*.py` |
| Raw Data | `data/raw/` |
| Cleaned Data | `data/processed/cleaned/` |
| Database | `data/processed/pipeline.db` |
| Logs | `logs/` |
| Examples | `examples/` |
| Tests | `tests/` |

## 💡 Available Operations

### Transformations
- `lowercase` - Convert to lowercase
- `uppercase` - Convert to uppercase
- `trim` - Remove leading/trailing spaces
- `remove_special_chars` - Remove non-alphanumeric
- `remove_whitespace` - Normalize whitespace

### Validation Types
- `email` - Email format validation
- `regex` - Custom regex pattern
- `numeric` - Must be numeric
- `required` - Cannot be null/empty

### Missing Value Strategies
- `drop` - Remove rows with missing values
- `fill` - Fill with specified value
- `flag` - Add boolean flag column

## 🏃 Running Options

### Basic Run
```bash
cd src
python pipeline.py
```

### Custom Config
```bash
python pipeline.py --config /path/to/config.yaml
```

### Demo Run
```bash
python demo.py
```

### With Logging
```bash
python pipeline.py 2>&1 | tee pipeline.log
```

## 📈 Monitoring

### Check Last Run
```python
from storage import MetadataManager, DatabaseManager

db = DatabaseManager(config)
metadata = MetadataManager(db)
recent = metadata.get_recent_runs(limit=1)
print(recent)
```

### View Quality Reports
```sql
SELECT table_name, total_rows, duplicates, memory_mb
FROM data_quality_reports
ORDER BY report_timestamp DESC;
```

## 🔐 Security

### Environment Variables
```bash
# Create .env file
cp .env.template .env

# Add credentials
DB_PASSWORD=your_password
API_TOKEN=your_token
```

### Use in Config
```yaml
database:
  password: ${DB_PASSWORD}  # Reads from environment
```

## 🚨 Common Errors

**"No module named 'pandas'"**
→ `pip install pandas`

**"Unable to open database file"**
→ Check directory permissions

**"No data was ingested"**
→ Verify file paths and enable sources in config

**"Column not found"**
→ Check column_mappings match actual column names

## 📦 Dependencies

Minimum required:
- pandas
- numpy

For full features:
- sqlalchemy (PostgreSQL)
- pyyaml (config)
- requests (API)
- openpyxl (Excel)

## 🎓 Learning Path

1. ✅ Run demo.py
2. ✅ Modify config to add new CSV
3. ✅ Add custom validation rule
4. ✅ Query results in Python
5. ✅ Create custom transformation
6. ✅ Add new data source type

## 📞 Support

- Check logs in `logs/` directory
- Review `README.md` for detailed docs
- Examine `demo.py` for working example
- Read `PROJECT_OVERVIEW.md` for architecture
