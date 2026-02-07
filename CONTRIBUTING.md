# Contributing to Data Pipeline

Thank you for considering contributing to this project! 🎉

## How to Contribute

### Reporting Bugs

If you find a bug, please create an issue with:
- A clear description of the bug
- Steps to reproduce
- Expected vs actual behavior
- Your environment (Python version, OS, etc.)
- Relevant logs or error messages

### Suggesting Features

Feature suggestions are welcome! Please:
- Check existing issues first to avoid duplicates
- Clearly describe the feature and its use case
- Explain why this feature would be useful

### Pull Requests

1. **Fork the repository**
   ```bash
   git clone https://github.com/yourusername/data-pipeline.git
   cd data-pipeline
   ```

2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes**
   - Follow the existing code style
   - Add tests for new functionality
   - Update documentation as needed
   - Ensure all tests pass

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "Add feature: your feature description"
   ```

5. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Create a Pull Request**
   - Provide a clear description of the changes
   - Reference any related issues
   - Include screenshots if applicable

## Development Setup

### Prerequisites
- Python 3.8 or higher
- Git

### Installation

```bash
# Clone your fork
git clone https://github.com/yourusername/data-pipeline.git
cd data-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest pytest-cov black flake8 mypy
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# View coverage report
open htmlcov/index.html
```

### Code Style

We use [Black](https://github.com/psf/black) for code formatting:

```bash
# Format code
black src/ tests/

# Check formatting
black --check src/ tests/
```

We use [flake8](https://flake8.pycqa.org/) for linting:

```bash
# Run linter
flake8 src/ tests/
```

## Code Guidelines

### Python Style
- Follow PEP 8
- Use type hints where appropriate
- Write docstrings for all public functions and classes
- Keep functions focused and single-purpose
- Maximum line length: 100 characters

### Documentation
- Update README.md for user-facing changes
- Add docstrings to new functions/classes
- Include inline comments for complex logic
- Update configuration examples if needed

### Testing
- Write tests for new features
- Maintain or improve code coverage
- Test edge cases and error conditions
- Use descriptive test names

### Commit Messages
- Use clear, descriptive commit messages
- Start with a verb (Add, Fix, Update, etc.)
- Reference issue numbers when applicable
- Keep the first line under 50 characters

Example:
```
Add CSV chunking for large file support

- Implement chunk-based reading for files > 1GB
- Add memory optimization tests
- Update documentation with examples

Fixes #123
```

## Adding New Features

### New Data Source

To add a new data source:

1. Create a new class in `src/ingestion.py`:
```python
class MySource(DataSource):
    def ingest(self) -> pd.DataFrame:
        # Implementation
        return df
```

2. Update configuration schema in README
3. Add tests in `tests/test_pipeline.py`
4. Document usage in examples

### New Cleaning Operation

To add a new cleaning operation:

1. Add the operation in `src/cleaning.py`:
```python
elif operation == 'my_operation':
    df[col] = df[col].apply(my_transform)
```

2. Document in configuration guide
3. Add test cases
4. Update examples

## Project Structure

```
src/
├── pipeline.py      # Main orchestrator - coordinate all steps
├── ingestion.py     # Data sources - add new sources here
├── cleaning.py      # Cleaning logic - add new operations here
└── storage.py       # Database - modify persistence logic here
```

## Release Process

1. Update version in `setup.py` (if applicable)
2. Update CHANGELOG.md
3. Create a new release on GitHub
4. Tag the release (e.g., `v1.0.0`)

## Questions?

If you have questions:
- Check existing [Issues](https://github.com/yourusername/data-pipeline/issues)
- Start a [Discussion](https://github.com/yourusername/data-pipeline/discussions)
- Reach out to maintainers

## Code of Conduct

### Our Standards

- Be respectful and inclusive
- Welcome newcomers
- Accept constructive criticism gracefully
- Focus on what's best for the community
- Show empathy towards others

### Unacceptable Behavior

- Harassment or discriminatory language
- Trolling or insulting comments
- Public or private harassment
- Publishing others' private information
- Other unethical or unprofessional conduct

## Attribution

This CONTRIBUTING.md is adapted from open-source contribution guidelines.

---

Thank you for contributing! 🚀
