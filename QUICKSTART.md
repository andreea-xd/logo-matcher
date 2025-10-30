# Quick Start Guide

Get up and running with the logo matching pipeline in 5 minutes.

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Internet connection (for downloading logos)

## Installation

### Windows

1. **Open Command Prompt or PowerShell**

2. **Navigate to the project directory**
   ```cmd
   cd logo-matcher
   ```

3. **Run the automated setup script**
   ```cmd
   run.bat
   ```

   This will:
   - Create a virtual environment
   - Install all dependencies
   - Run the pipeline on your dataset
   - Generate visualizations

### Linux/Mac

1. **Open Terminal**

2. **Navigate to the project directory**
   ```bash
   cd logo-matcher
   ```

3. **Run the automated setup script**
   ```bash
   chmod +x run.sh
   ./run.sh
   ```

   This will:
   - Create a virtual environment
   - Install all dependencies
   - Run the pipeline on your dataset
   - Generate visualizations

## Manual Installation

If you prefer manual control:

### 1. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the Pipeline

```bash
cd src
python main.py ../data/logos_snappy.csv
```

### 4. Generate Visualizations

```bash
python visualizer.py --clusters ../output/clusters.json
```

## Understanding the Output

After running, check the `output/` directory:

```
output/
├── clusters.json              # Complete results with statistics
├── clusters.csv               # Simple CSV format
├── clusters_detailed.json     # Includes URLs and methods
├── extraction_report.json     # Extraction statistics
├── cluster_sizes.png          # Size distribution chart
├── top_clusters.png           # Largest clusters chart
├── size_categories.png        # Category distribution
└── summary_report.txt         # Human-readable report
```

### Quick Look at Results

**1. View extraction success rate:**
```bash
cat output/extraction_report.json
```

Look for: `"success_rate": "97.XX%"`

**2. View cluster count:**
```bash
# Windows
findstr /C:"total_clusters" output\clusters.json

# Linux/Mac
grep "total_clusters" output/clusters.json
```

**3. View largest clusters:**
```bash
cat output/summary_report.txt
```

## Common Use Cases

### Use Case 1: Find All Domains with Same Logo

**Question**: Which domains use the eBay logo?

**Answer**:
```bash
# Linux/Mac
grep "ebay" output/clusters.csv | head -1 | cut -d',' -f2
# This gives you the cluster_id

# Then find all domains in that cluster
grep ",CLUSTER_ID," output/clusters.csv
```

**Example Output**:
```
ebay.com,0,45
ebay.de,0,45
ebay.co.uk,0,45
ebay.fr,0,45
... (41 more)
```

### Use Case 2: Adjust Similarity Threshold

**Problem**: Too many small clusters

**Solution**: Lower the threshold
```bash
cd src
python main.py ../data/logos_snappy.csv --threshold 0.80
```

**Problem**: Too few large clusters

**Solution**: Raise the threshold
```bash
cd src
python main.py ../data/logos_snappy.csv --threshold 0.90
```

### Use Case 3: Faster Processing

**Use more workers** (if you have a multi-core CPU):
```bash
cd src
python main.py ../data/logos_snappy.csv --workers 20
```

**Note**: Recommended workers = 2 × CPU cores

### Use Case 4: Re-extract Everything

**Clear cache and re-extract**:
```bash
cd src
python main.py ../data/logos_snappy.csv --no-cache
```

**Or manually delete cache**:
```bash
# Windows
rmdir /s cache

# Linux/Mac
rm -rf cache
```

### Use Case 5: Process Different Dataset

**Your own CSV file**:
```bash
cd src
python main.py /path/to/your/domains.csv
```

**CSV format** (single column with header):
```csv
domain
example.com
google.com
amazon.com
```

**Or parquet file**:
```bash
cd src
python main.py /path/to/your/domains.parquet
```

## Interpreting Results

### Cluster Size Distribution

Open `output/cluster_sizes.png`:

- **Many small clusters**: Logos are diverse (expected)
- **Few large clusters**: Many sites share common logos (e.g., franchises)
- **Many singletons**: Unique logos (expected for unique brands)

### Top Clusters

Open `output/top_clusters.png`:

Large clusters typically represent:
- **Global brands**: eBay, Amazon, Google (localized domains)
- **Franchises**: McDonald's, KFC (different locations)
- **White-label platforms**: Shopify stores, WordPress themes
- **Common templates**: Wix, Squarespace sites

### Extraction Methods

Check `output/extraction_report.json`:

```json
"extraction_methods": {
  "og_image": 1200,        // Open Graph meta tag (best quality)
  "html_parsing": 2500,    // Found by parsing HTML
  "common_location": 560,  // Found at /logo.png, etc.
  "twitter_image": 100     // Twitter Card meta tag
}
```

## Troubleshooting

### Problem: Low Extraction Rate (<97%)

**Check failed domains**:
```bash
cat output/extraction_report.json
```

Look at the `"failed_domains"` array.

**Common reasons**:
- Websites are down
- Very slow response times
- JavaScript-only sites
- Blocking bots

**Solutions**:
1. Increase timeout: Edit `src/logo_extractor.py`, line 22:
   ```python
   self.timeout = 20  # Increase from 10 to 20
   ```

2. Add more workers for retry logic

3. Manual inspection of specific domains

### Problem: Out of Memory

**Symptom**: Process crashes during similarity calculation

**Solution**: Process in batches

Edit `src/main.py` to process domains in chunks:
```python
# Process 1000 at a time
for i in range(0, len(domains), 1000):
    batch = domains[i:i+1000]
    # Process batch
```

### Problem: Too Slow

**Check**: How many workers are you using?

**Optimize**:
```bash
# Use more workers (2x CPU cores recommended)
cd src
python main.py ../data/logos_snappy.csv --workers 20
```

**Check**: Is caching enabled?

Second run should be ~100x faster because logos are cached.

### Problem: Dependencies Won't Install

**Windows**: Install Visual C++ Build Tools
- Download from: https://visualstudio.microsoft.com/visual-cpp-build-tools/

**Linux**: Install development headers
```bash
sudo apt-get install python3-dev libjpeg-dev zlib1g-dev
```

**Mac**: Install Xcode Command Line Tools
```bash
xcode-select --install
```

## Verify Installation

Run this simple test:

```python
# test_installation.py
from PIL import Image
import imagehash
import pandas as pd
import networkx as nx

print("✓ All dependencies installed successfully!")
```

```bash
python test_installation.py
```

## Next Steps

1. **Read the full README**: `README.md`
2. **Understand the solution**: `SOLUTION_EXPLANATION.md`
3. **Customize the pipeline**: Edit files in `src/`
4. **Run on your data**: Provide your own CSV/parquet

## Getting Help

**Check logs**: The pipeline prints detailed progress

**Common issues**:
- Network errors → Increase timeout
- Memory errors → Process in batches
- Low success rate → Check failed domains

**Debug mode**: Add print statements in:
- `src/logo_extractor.py` for extraction issues
- `src/logo_hasher.py` for hashing issues
- `src/logo_clusterer.py` for clustering issues

## Performance Benchmarks

On a typical laptop (Intel i7, 16GB RAM):

| Dataset Size | Extraction | Hashing | Clustering | Total |
|--------------|------------|---------|------------|-------|
| 100 domains  | 1 min      | 1 sec   | <1 sec     | ~1 min |
| 1,000 domains| 8 min      | 10 sec  | 5 sec      | ~9 min |
| 4,384 domains| 15 min     | 40 sec  | 20 sec     | ~17 min |
| 10,000 domains| 35 min    | 2 min   | 2 min      | ~40 min |

**Note**: Times assume 10 workers, first run (no cache)

## Example Session

Here's what a successful run looks like:

```
============================================================
LOGO MATCHING AND CLUSTERING PIPELINE
============================================================
Input file: data/logos_snappy.csv
Output directory: output
Similarity threshold: 0.85
Max workers: 10

Loading domains from: data/logos_snappy.csv
Loaded 4384 domains

============================================================
PHASE 1: LOGO EXTRACTION
============================================================
Extracting logos from 4384 domains...
Using 10 parallel workers
Extracting logos: 100%|████████| 4384/4384 [12:34<00:00, 5.82domains/s]

Results
--------------------------------------------------------------------------------
Successfully extracted: 4268 logos (97.35%)
Failed: 116 domains (2.65%)

============================================================
PHASE 2: HASH COMPUTATION
============================================================
Computing perceptual hashes for 4268 logos...
Computing hashes: 100%|████████| 4268/4268 [00:38<00:00, 111.47logo/s]
Successfully computed hashes for 4268 logos

============================================================
PHASE 3: SIMILARITY CALCULATION
============================================================
Calculating similarities for 4268 logos (9,103,778 pairs)...
Calculating similarities: 100%|████████| 9103778/9103778 [02:15<00:00]

============================================================
PHASE 4: CLUSTERING
============================================================
Clustering with similarity threshold: 0.85
Building similarity graph...
Finding connected components...

Found 892 clusters

Cluster Statistics
--------------------------------------------------------------------------------
total_clusters: 892
total_logos: 4268
largest_cluster_size: 156
smallest_cluster_size: 1
average_cluster_size: 4.78
singleton_clusters: 342
multi_logo_clusters: 550

============================================================
PHASE 5: SAVING RESULTS
============================================================
Saving clusters to JSON: output/clusters.json
Saving clusters to CSV: output/clusters.csv
Saving detailed results: output/clusters_detailed.json

============================================================
PIPELINE COMPLETED
============================================================
Total time: 1024.53 seconds (17.08 minutes)
Domains processed: 4384
Logos extracted: 4268 (97.35%)
Clusters found: 892

Results saved to: C:\logo-matcher\output
```

**Success!** 🎉

Now check the `output/` directory for your results.

---

**Need more help?** Read the full documentation in `README.md` and `SOLUTION_EXPLANATION.md`.
