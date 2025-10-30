#!/bin/bash

echo "============================================================"
echo "Logo Matcher - Quick Start"
echo "============================================================"
echo

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt
echo

# Run the pipeline
echo "============================================================"
echo "Running Logo Matching Pipeline"
echo "============================================================"
echo
cd src
python main.py ../data/logos_snappy.csv --workers 10 --threshold 0.85
cd ..
echo

# Generate visualizations
echo "============================================================"
echo "Generating Visualizations"
echo "============================================================"
echo
cd src
python visualizer.py --clusters ../output/clusters.json --extraction-report ../output/extraction_report.json
cd ..
echo

echo "============================================================"
echo "Pipeline Complete!"
echo "============================================================"
echo
echo "Results saved to: output/"
echo "- clusters.json (full results)"
echo "- clusters.csv (simple format)"
echo "- clusters_detailed.json (with URLs)"
echo "- extraction_report.json (statistics)"
echo "- *.png (visualizations)"
echo "- summary_report.txt (text report)"
echo
