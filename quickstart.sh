#!/bin/bash
# Quick Start Script for Data Pipeline

echo "========================================"
echo "Data Pipeline - Quick Start"
echo "========================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8+"
    exit 1
fi

echo "✓ Python found: $(python3 --version)"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install -q -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✓ Dependencies installed"
else
    echo "❌ Failed to install dependencies"
    exit 1
fi

# Create necessary directories
echo ""
echo "Creating directories..."
mkdir -p data/raw data/processed/cleaned logs

echo "✓ Directories created"

# Run the pipeline
echo ""
echo "Running pipeline..."
echo "----------------------------------------"

cd src
python pipeline.py --config ../config/pipeline_config.yaml

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "✓ Pipeline completed successfully!"
    echo "========================================"
    echo ""
    echo "Next steps:"
    echo "1. Check logs/ directory for execution logs"
    echo "2. Query data: sqlite3 data/processed/pipeline.db"
    echo "3. View cleaned data: ls data/processed/cleaned/"
    echo ""
else
    echo ""
    echo "❌ Pipeline failed. Check logs for details."
    exit 1
fi
