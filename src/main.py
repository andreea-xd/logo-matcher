"""
Main Pipeline for Logo Matching and Clustering
Orchestrates the entire process: extraction, hashing, clustering, and output
"""

import pandas as pd
from pathlib import Path
import json
from typing import List, Dict, Set
from tqdm import tqdm
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import pickle
from PIL import Image

from logo_extractor import LogoExtractor
from logo_hasher import LogoHasher
from logo_clusterer import LogoClusterer


class LogoMatchingPipeline:
    """
    Complete pipeline for logo matching and clustering
    """

    def __init__(self,
                 output_dir: str = 'output',
                 cache_dir: str = 'cache',
                 max_workers: int = 10,
                 similarity_threshold: float = 0.85):
        """
        Initialize the pipeline

        Args:
            output_dir: Directory for output files
            cache_dir: Directory for caching extracted logos and hashes
            max_workers: Number of parallel workers for extraction
            similarity_threshold: Threshold for clustering
        """
        self.output_dir = Path(output_dir)
        self.cache_dir = Path(cache_dir)
        self.max_workers = max_workers
        self.similarity_threshold = similarity_threshold

        # Create directories
        self.output_dir.mkdir(exist_ok=True)
        self.cache_dir.mkdir(exist_ok=True)
        (self.cache_dir / 'logos').mkdir(exist_ok=True)
        (self.cache_dir / 'hashes').mkdir(exist_ok=True)

        # Initialize components
        self.extractor = LogoExtractor()
        self.hasher = LogoHasher(hash_size=16)
        self.clusterer = LogoClusterer(similarity_threshold=similarity_threshold)

        # Storage
        self.logos: Dict[str, Image.Image] = {}
        self.logo_urls: Dict[str, str] = {}
        self.logo_methods: Dict[str, str] = {}
        self.hashes: Dict[str, Dict] = {}
        self.failed_domains: List[str] = []

    def load_domains(self, input_file: str) -> List[str]:
        """
        Load domains from input file

        Args:
            input_file: Path to CSV or parquet file

        Returns:
            List of domains
        """
        print(f"\nLoading domains from: {input_file}")

        file_path = Path(input_file)

        if file_path.suffix == '.parquet':
            df = pd.read_parquet(file_path)
        elif file_path.suffix == '.csv':
            df = pd.read_csv(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")

        # Assume the domain column is named 'domain' or is the first column
        if 'domain' in df.columns:
            domains = df['domain'].tolist()
        else:
            domains = df.iloc[:, 0].tolist()

        # Clean domains
        domains = [str(d).strip() for d in domains if pd.notna(d)]

        print(f"Loaded {len(domains)} domains")
        return domains

    def extract_logo_for_domain(self, domain: str) -> tuple:
        """
        Extract logo for a single domain with caching

        Args:
            domain: Domain name

        Returns:
            Tuple of (domain, success, logo, logo_url, method)
        """
        # Check cache first
        cache_file = self.cache_dir / 'logos' / f"{self.extractor.get_domain_hash(domain)}.pkl"

        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                return (domain, True, cached_data['logo'], cached_data['url'], cached_data['method'])
            except:
                pass

        # Extract logo
        try:
            result = self.extractor.extract_logo(domain)

            if result:
                logo, logo_url, method = result

                # Cache the result
                try:
                    with open(cache_file, 'wb') as f:
                        pickle.dump({
                            'logo': logo,
                            'url': logo_url,
                            'method': method,
                            'domain': domain
                        }, f)
                except:
                    pass

                return (domain, True, logo, logo_url, method)
            else:
                return (domain, False, None, None, None)

        except Exception as e:
            return (domain, False, None, None, None)

    def extract_logos(self, domains: List[str], use_cache: bool = True):
        """
        Extract logos from all domains

        Args:
            domains: List of domain names
            use_cache: Whether to use cached results
        """
        print(f"\n{'='*80}")
        print("PHASE 1: LOGO EXTRACTION")
        print(f"{'='*80}")
        print(f"Extracting logos from {len(domains)} domains...")
        print(f"Using {self.max_workers} parallel workers")

        successful = 0
        failed = 0

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            futures = {
                executor.submit(self.extract_logo_for_domain, domain): domain
                for domain in domains
            }

            # Process results with progress bar
            with tqdm(total=len(domains), desc="Extracting logos", unit="domain") as pbar:
                for future in as_completed(futures):
                    domain, success, logo, logo_url, method = future.result()

                    if success:
                        self.logos[domain] = logo
                        self.logo_urls[domain] = logo_url
                        self.logo_methods[domain] = method
                        successful += 1
                    else:
                        self.failed_domains.append(domain)
                        failed += 1

                    pbar.update(1)
                    pbar.set_postfix({
                        'Success': successful,
                        'Failed': failed,
                        'Rate': f"{successful/(successful+failed)*100:.1f}%"
                    })

        success_rate = successful / len(domains) * 100
        print(f"\n{'Results':-^80}")
        print(f"Successfully extracted: {successful} logos ({success_rate:.2f}%)")
        print(f"Failed: {failed} domains ({100-success_rate:.2f}%)")

        # Save extraction report
        self._save_extraction_report(domains, successful, failed, success_rate)

        return success_rate

    def _save_extraction_report(self, domains: List[str], successful: int,
                               failed: int, success_rate: float):
        """Save extraction report"""
        report = {
            'total_domains': len(domains),
            'successful': successful,
            'failed': failed,
            'success_rate': f"{success_rate:.2f}%",
            'extraction_methods': self._count_methods(),
            'failed_domains': self.failed_domains[:100]  # Save first 100
        }

        with open(self.output_dir / 'extraction_report.json', 'w') as f:
            json.dump(report, f, indent=2)

    def _count_methods(self) -> Dict[str, int]:
        """Count extraction methods used"""
        from collections import Counter
        return dict(Counter(self.logo_methods.values()))

    def compute_hashes(self):
        """
        Compute perceptual hashes for all extracted logos
        """
        print(f"\n{'='*80}")
        print("PHASE 2: HASH COMPUTATION")
        print(f"{'='*80}")
        print(f"Computing perceptual hashes for {len(self.logos)} logos...")

        for domain, logo in tqdm(self.logos.items(), desc="Computing hashes", unit="logo"):
            try:
                hashes = self.hasher.compute_hashes(logo)
                self.hashes[domain] = hashes
            except Exception as e:
                print(f"\nError computing hash for {domain}: {e}")

        print(f"Successfully computed hashes for {len(self.hashes)} logos")

        # Save hashes
        hash_file = self.cache_dir / 'hashes' / 'all_hashes.pkl'
        with open(hash_file, 'wb') as f:
            pickle.dump(self.hashes, f)

        print(f"Hashes saved to: {hash_file}")

    def _calculate_similarity_batch(self, batch_data):
        """
        Calculate similarities for a batch of domain pairs
        Helper function for parallel processing

        Args:
            batch_data: Tuple of (domain pairs, hashes dict)

        Returns:
            Dictionary of similarities for this batch
        """
        pairs, hashes = batch_data
        batch_results = {}

        for domain1, domain2 in pairs:
            try:
                similarity = self.hasher.calculate_similarity(
                    hashes[domain1],
                    hashes[domain2],
                    early_exit=True
                )
                batch_results[(domain1, domain2)] = similarity
                batch_results[(domain2, domain1)] = similarity
            except:
                continue

        return batch_results

    def build_similarity_matrix(self) -> Dict:
        """
        Build similarity matrix between all logo pairs
        Optimized with parallel processing and batching

        Returns:
            Dictionary mapping (domain1, domain2) to similarity score
        """
        print(f"\n{'='*80}")
        print("PHASE 3: SIMILARITY CALCULATION")
        print(f"{'='*80}")

        domains = list(self.hashes.keys())
        n = len(domains)
        total_pairs = n * (n - 1) // 2

        print(f"Calculating similarities for {n} logos ({total_pairs:,} pairs)...")
        print(f"Using {self.max_workers} parallel workers for similarity calculation...")

        # Generate all pairs
        all_pairs = []
        for i, domain1 in enumerate(domains):
            for domain2 in domains[i+1:]:
                all_pairs.append((domain1, domain2))

        # Split into batches for parallel processing
        batch_size = max(100, total_pairs // (self.max_workers * 10))
        batches = []
        for i in range(0, len(all_pairs), batch_size):
            batch_pairs = all_pairs[i:i+batch_size]
            batches.append((batch_pairs, self.hashes))

        similarity_matrix = {}

        # Process batches in parallel
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = [executor.submit(self._calculate_similarity_batch, batch) for batch in batches]

            with tqdm(total=total_pairs, desc="Calculating similarities", unit="pair") as pbar:
                for future in as_completed(futures):
                    try:
                        batch_results = future.result()
                        similarity_matrix.update(batch_results)
                        # Update progress by half the batch size (since we add both directions)
                        pbar.update(len(batch_results) // 2)
                    except Exception as e:
                        continue

        # Save similarity matrix
        similarity_file = self.cache_dir / 'similarity_matrix.pkl'
        with open(similarity_file, 'wb') as f:
            pickle.dump(similarity_matrix, f)

        print(f"Similarity matrix saved to: {similarity_file}")
        print(f"Total similarity pairs calculated: {len(similarity_matrix) // 2:,}")

        return similarity_matrix

    def cluster_logos(self, similarity_matrix: Dict) -> List[Set[str]]:
        """
        Cluster logos based on similarity

        Args:
            similarity_matrix: Similarity scores between logo pairs

        Returns:
            List of clusters
        """
        print(f"\n{'='*80}")
        print("PHASE 4: CLUSTERING")
        print(f"{'='*80}")
        print(f"Clustering with similarity threshold: {self.similarity_threshold}")

        domains = list(self.hashes.keys())

        # Build similarity graph
        print("Building similarity graph...")
        self.clusterer.build_similarity_graph(domains, similarity_matrix)

        # Cluster using connected components
        print("Finding connected components...")
        clusters = self.clusterer.cluster_by_connected_components()

        print(f"\nFound {len(clusters)} clusters")

        # Get statistics
        stats = self.clusterer.get_cluster_statistics(clusters)
        print(f"\n{'Cluster Statistics':-^80}")
        for key, value in stats.items():
            if key != 'cluster_size_distribution':
                print(f"{key}: {value}")

        print(f"\n{'Cluster Size Distribution':-^80}")
        for size_range, count in stats['cluster_size_distribution'].items():
            print(f"{size_range}: {count}")

        return clusters

    def save_results(self, clusters: List[Set[str]]):
        """
        Save clustering results in multiple formats

        Args:
            clusters: List of clusters
        """
        print(f"\n{'='*80}")
        print("PHASE 5: SAVING RESULTS")
        print(f"{'='*80}")

        # Save as JSON
        json_file = self.output_dir / 'clusters.json'
        print(f"Saving clusters to JSON: {json_file}")
        self.clusterer.export_clusters(clusters, str(json_file))

        # Save as CSV
        csv_file = self.output_dir / 'clusters.csv'
        print(f"Saving clusters to CSV: {csv_file}")
        self.clusterer.export_clusters_csv(clusters, str(csv_file))

        # Save detailed results with URLs and methods
        detailed_file = self.output_dir / 'clusters_detailed.json'
        print(f"Saving detailed results: {detailed_file}")
        self._save_detailed_results(clusters, detailed_file)

        print(f"\n{'='*80}")
        print("RESULTS SAVED SUCCESSFULLY")
        print(f"{'='*80}")
        print(f"Output directory: {self.output_dir.absolute()}")
        print(f"Files created:")
        print(f"  - {json_file.name}")
        print(f"  - {csv_file.name}")
        print(f"  - {detailed_file.name}")
        print(f"  - extraction_report.json")

    def _save_detailed_results(self, clusters: List[Set[str]], output_file: Path):
        """Save detailed results with logo URLs and extraction methods"""
        detailed_data = {
            'clusters': [
                {
                    'cluster_id': i,
                    'size': len(cluster),
                    'domains': [
                        {
                            'domain': domain,
                            'logo_url': self.logo_urls.get(domain, 'N/A'),
                            'extraction_method': self.logo_methods.get(domain, 'N/A')
                        }
                        for domain in sorted(cluster)
                    ]
                }
                for i, cluster in enumerate(clusters)
            ],
            'statistics': self.clusterer.get_cluster_statistics(clusters)
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(detailed_data, f, indent=2, ensure_ascii=False)

    def run(self, input_file: str, use_cache: bool = True):
        """
        Run the complete pipeline

        Args:
            input_file: Path to input CSV/parquet file
            use_cache: Whether to use cached results
        """
        start_time = time.time()

        print(f"\n{'='*80}")
        print("LOGO MATCHING AND CLUSTERING PIPELINE")
        print(f"{'='*80}")
        print(f"Input file: {input_file}")
        print(f"Output directory: {self.output_dir}")
        print(f"Similarity threshold: {self.similarity_threshold}")
        print(f"Max workers: {self.max_workers}")

        # Load domains
        domains = self.load_domains(input_file)

        # Phase 1: Extract logos
        success_rate = self.extract_logos(domains, use_cache=use_cache)

        if success_rate < 97.0:
            print(f"\nWARNING: Success rate ({success_rate:.2f}%) is below target (97%)")
            print("Consider adjusting extraction strategies or adding fallback methods")

        # Phase 2: Compute hashes
        self.compute_hashes()

        # Phase 3: Calculate similarities
        similarity_matrix = self.build_similarity_matrix()

        # Phase 4: Cluster
        clusters = self.cluster_logos(similarity_matrix)

        # Phase 5: Save results
        self.save_results(clusters)

        # Summary
        elapsed = time.time() - start_time
        print(f"\n{'='*80}")
        print("PIPELINE COMPLETED")
        print(f"{'='*80}")
        print(f"Total time: {elapsed:.2f} seconds ({elapsed/60:.2f} minutes)")
        print(f"Domains processed: {len(domains)}")
        print(f"Logos extracted: {len(self.logos)} ({success_rate:.2f}%)")
        print(f"Clusters found: {len(clusters)}")
        print(f"\nResults saved to: {self.output_dir.absolute()}")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description='Logo Matching and Clustering Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py data/logos_snappy.csv
  python main.py logos.snappy.parquet --threshold 0.90 --workers 20
  python main.py data/logos_snappy.csv --no-cache
        """
    )

    parser.add_argument('input_file', help='Input CSV or Parquet file with domains')
    parser.add_argument('--output-dir', default='output', help='Output directory (default: output)')
    parser.add_argument('--cache-dir', default='cache', help='Cache directory (default: cache)')
    parser.add_argument('--threshold', type=float, default=0.85,
                       help='Similarity threshold for clustering (default: 0.85)')
    parser.add_argument('--workers', type=int, default=10,
                       help='Number of parallel workers (default: 10)')
    parser.add_argument('--no-cache', action='store_true',
                       help='Disable caching and re-extract all logos')

    args = parser.parse_args()

    # Create and run pipeline
    pipeline = LogoMatchingPipeline(
        output_dir=args.output_dir,
        cache_dir=args.cache_dir,
        max_workers=args.workers,
        similarity_threshold=args.threshold
    )

    pipeline.run(args.input_file, use_cache=not args.no_cache)


if __name__ == '__main__':
    main()
