# 🚀 START HERE - How to Run the Project

## ✅ Installation Complete!

All dependencies are installed. You're ready to go!

---

## 🎯 Option 1: Quick Test (RECOMMENDED FOR FIRST RUN)

Test on just 20 domains to see how it works (~2 minutes):

```bash
cd src
python main.py ../data/test_20_domains.csv --workers 5
```

This will:
- Extract logos from 20 websites
- Show you how the pipeline works
- Create results in `output/` folder
- Be very fast so you can see it working

---

## 🔥 Option 2: Full Run on All 4,384 Domains

Run on the complete dataset (~15-20 minutes):

```bash
cd src
python main.py ../data/logos_snappy.csv --workers 10
```

Or use the parquet file directly:

```bash
cd src
python main.py ../logos.snappy.parquet --workers 10
```

---

## 📊 Option 3: After Running - Generate Visualizations

After either run completes, generate charts and reports:

```bash
cd src
python visualizer.py --clusters ../output/clusters.json
```

---

## 📁 What You'll Get

After running, check the `output/` folder:

```
output/
├── clusters.json              <- Main results with all clusters
├── clusters.csv               <- Simple format (domain, cluster_id, size)
├── clusters_detailed.json     <- Includes logo URLs and methods
├── extraction_report.json     <- Statistics (success rate, methods)
├── cluster_sizes.png          <- Visualization (after running visualizer)
├── top_clusters.png           <- Visualization (after running visualizer)
├── size_categories.png        <- Visualization (after running visualizer)
└── summary_report.txt         <- Human-readable report (after visualizer)
```

---

## 🔍 View Results

### See extraction success rate:
```bash
python -c "import json; print(json.load(open('output/extraction_report.json', 'r'))['success_rate'])"
```

### See how many clusters found:
```bash
python -c "import json; print('Total clusters:', json.load(open('output/clusters.json', 'r'))['statistics']['total_clusters'])"
```

### View first 10 results in CSV:
```bash
head -20 output/clusters.csv
```

### Open the summary report:
```bash
notepad output/summary_report.txt
```

---

## ⚙️ Advanced Options

### Adjust similarity threshold:
```bash
# More strict matching (fewer, tighter clusters)
python main.py ../data/logos_snappy.csv --threshold 0.90

# More lenient matching (more, larger clusters)
python main.py ../data/logos_snappy.csv --threshold 0.80
```

### Use more workers (faster extraction):
```bash
python main.py ../data/logos_snappy.csv --workers 20
```

### Clear cache and re-extract:
```bash
python main.py ../data/logos_snappy.csv --no-cache
```

---

## 🐛 Troubleshooting

### If you get errors:

**Network errors:** Some websites might be slow or down. This is normal - the pipeline handles it.

**Timeout errors:** Increase timeout by editing `src/logo_extractor.py` line 22:
```python
self.timeout = 20  # increase from 10 to 20
```

**Memory errors:** Use fewer workers:
```bash
python main.py ../data/logos_snappy.csv --workers 5
```

---

## 📖 Next Steps

1. ✅ **First**: Run the quick test (Option 1)
2. 📊 **Then**: Check `output/` folder for results
3. 🎨 **Optional**: Generate visualizations
4. 🚀 **Finally**: Run full dataset (Option 2)
5. 📚 **Learn**: Read `SOLUTION_EXPLANATION.md` to understand how it works

---

## 💡 What the Pipeline Does

```
Input: List of domains
   ↓
1. Extract logos (multiple strategies)
   ↓
2. Create perceptual hashes (5 types)
   ↓
3. Calculate similarity (Hamming distance)
   ↓
4. Cluster using graph algorithm (NOT ML!)
   ↓
Output: Grouped websites by logo similarity
```

**No machine learning clustering used!**
- Uses Connected Components (graph theory)
- Perceptual hashing for image similarity
- Fully explainable and deterministic

---

## 🎉 You're Ready!

Run this command to start:

```bash
cd src
python main.py ../data/test_20_domains.csv --workers 5
```

Watch the progress bars and see the magic happen! ✨
