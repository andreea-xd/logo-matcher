"""
Visualization Module
Creates visual reports and analysis of clustering results
"""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from pathlib import Path
from typing import List, Set, Dict
import json
from collections import Counter
import numpy as np


class ClusterVisualizer:
    """
    Creates visualizations for clustering results
    """

    def __init__(self, output_dir: str = 'output'):
        """
        Initialize visualizer

        Args:
            output_dir: Directory for output files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Set style
        sns.set_style('whitegrid')
        plt.rcParams['figure.figsize'] = (12, 8)

    def load_results(self, clusters_file: str) -> tuple:
        """
        Load clustering results from JSON

        Args:
            clusters_file: Path to clusters JSON file

        Returns:
            Tuple of (clusters, statistics)
        """
        with open(clusters_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        clusters = [set(c['domains']) for c in data['clusters']]
        statistics = data['statistics']

        return clusters, statistics

    def plot_cluster_size_distribution(self, clusters: List[Set[str]],
                                      output_file: str = 'cluster_sizes.png'):
        """
        Plot distribution of cluster sizes

        Args:
            clusters: List of clusters
            output_file: Output filename
        """
        cluster_sizes = [len(c) for c in clusters]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

        # Histogram
        ax1.hist(cluster_sizes, bins=50, edgecolor='black', alpha=0.7)
        ax1.set_xlabel('Cluster Size', fontsize=12)
        ax1.set_ylabel('Frequency', fontsize=12)
        ax1.set_title('Distribution of Cluster Sizes', fontsize=14, fontweight='bold')
        ax1.grid(True, alpha=0.3)

        # Add statistics text
        stats_text = (
            f'Total Clusters: {len(clusters)}\n'
            f'Mean Size: {np.mean(cluster_sizes):.2f}\n'
            f'Median Size: {np.median(cluster_sizes):.0f}\n'
            f'Max Size: {max(cluster_sizes)}\n'
            f'Singletons: {sum(1 for s in cluster_sizes if s == 1)}'
        )
        ax1.text(0.95, 0.95, stats_text,
                transform=ax1.transAxes,
                verticalalignment='top',
                horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                fontsize=10)

        # Box plot
        ax2.boxplot(cluster_sizes, vert=True)
        ax2.set_ylabel('Cluster Size', fontsize=12)
        ax2.set_title('Cluster Size Box Plot', fontsize=14, fontweight='bold')
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        output_path = self.output_dir / output_file
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"Saved cluster size distribution to: {output_path}")

    def plot_top_clusters(self, clusters: List[Set[str]],
                         top_n: int = 20,
                         output_file: str = 'top_clusters.png'):
        """
        Plot top N largest clusters

        Args:
            clusters: List of clusters
            top_n: Number of top clusters to show
            output_file: Output filename
        """
        # Sort by size
        sorted_clusters = sorted(clusters, key=len, reverse=True)[:top_n]
        sizes = [len(c) for c in sorted_clusters]
        labels = [f"Cluster {i+1}" for i in range(len(sorted_clusters))]

        fig, ax = plt.subplots(figsize=(14, 8))

        colors = sns.color_palette('viridis', len(sorted_clusters))
        bars = ax.barh(labels, sizes, color=colors, edgecolor='black')

        ax.set_xlabel('Number of Domains', fontsize=12)
        ax.set_ylabel('Cluster', fontsize=12)
        ax.set_title(f'Top {top_n} Largest Clusters', fontsize=14, fontweight='bold')
        ax.invert_yaxis()

        # Add value labels on bars
        for i, (bar, size) in enumerate(zip(bars, sizes)):
            ax.text(size + max(sizes)*0.01, bar.get_y() + bar.get_height()/2,
                   f'{size}',
                   va='center', fontsize=9)

        plt.tight_layout()
        output_path = self.output_dir / output_file
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"Saved top clusters plot to: {output_path}")

    def plot_size_categories(self, clusters: List[Set[str]],
                           output_file: str = 'size_categories.png'):
        """
        Plot clusters grouped by size categories

        Args:
            clusters: List of clusters
            output_file: Output filename
        """
        cluster_sizes = [len(c) for c in clusters]

        categories = {
            'Singleton (1)': sum(1 for s in cluster_sizes if s == 1),
            'Small (2-5)': sum(1 for s in cluster_sizes if 2 <= s <= 5),
            'Medium (6-10)': sum(1 for s in cluster_sizes if 6 <= s <= 10),
            'Large (11-20)': sum(1 for s in cluster_sizes if 11 <= s <= 20),
            'Very Large (21-50)': sum(1 for s in cluster_sizes if 21 <= s <= 50),
            'Huge (50+)': sum(1 for s in cluster_sizes if s > 50)
        }

        # Remove empty categories
        categories = {k: v for k, v in categories.items() if v > 0}

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))

        # Bar chart
        colors = sns.color_palette('Set2', len(categories))
        bars = ax1.bar(categories.keys(), categories.values(), color=colors, edgecolor='black')
        ax1.set_xlabel('Cluster Size Category', fontsize=12)
        ax1.set_ylabel('Number of Clusters', fontsize=12)
        ax1.set_title('Clusters by Size Category', fontsize=14, fontweight='bold')
        ax1.tick_params(axis='x', rotation=45)

        # Add value labels
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height)}',
                    ha='center', va='bottom', fontsize=10)

        # Pie chart
        ax2.pie(categories.values(), labels=categories.keys(), autopct='%1.1f%%',
               colors=colors, startangle=90, textprops={'fontsize': 10})
        ax2.set_title('Proportion of Clusters by Size', fontsize=14, fontweight='bold')

        plt.tight_layout()
        output_path = self.output_dir / output_file
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"Saved size categories plot to: {output_path}")

    def create_summary_report(self, clusters: List[Set[str]],
                            statistics: Dict,
                            extraction_report_file: str = None,
                            output_file: str = 'summary_report.txt'):
        """
        Create a text summary report

        Args:
            clusters: List of clusters
            statistics: Clustering statistics
            extraction_report_file: Optional path to extraction report
            output_file: Output filename
        """
        output_path = self.output_dir / output_file

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("="*80 + "\n")
            f.write("LOGO MATCHING AND CLUSTERING - SUMMARY REPORT\n")
            f.write("="*80 + "\n\n")

            # Extraction Statistics
            if extraction_report_file and Path(extraction_report_file).exists():
                with open(extraction_report_file, 'r') as ef:
                    extraction_data = json.load(ef)

                f.write("LOGO EXTRACTION RESULTS\n")
                f.write("-"*80 + "\n")
                f.write(f"Total domains: {extraction_data['total_domains']}\n")
                f.write(f"Successfully extracted: {extraction_data['successful']}\n")
                f.write(f"Failed: {extraction_data['failed']}\n")
                f.write(f"Success rate: {extraction_data['success_rate']}\n\n")

                f.write("Extraction Methods Used:\n")
                for method, count in extraction_data['extraction_methods'].items():
                    f.write(f"  {method}: {count}\n")
                f.write("\n")

            # Clustering Statistics
            f.write("CLUSTERING RESULTS\n")
            f.write("-"*80 + "\n")
            f.write(f"Total clusters: {statistics['total_clusters']}\n")
            f.write(f"Total logos clustered: {statistics['total_logos']}\n")
            f.write(f"Largest cluster size: {statistics['largest_cluster_size']}\n")
            f.write(f"Smallest cluster size: {statistics['smallest_cluster_size']}\n")
            f.write(f"Average cluster size: {statistics['average_cluster_size']:.2f}\n")
            f.write(f"Singleton clusters: {statistics['singleton_clusters']}\n")
            f.write(f"Multi-logo clusters: {statistics['multi_logo_clusters']}\n\n")

            f.write("Cluster Size Distribution:\n")
            for category, count in statistics['cluster_size_distribution'].items():
                f.write(f"  {category}: {count}\n")
            f.write("\n")

            # Top clusters
            sorted_clusters = sorted(clusters, key=len, reverse=True)
            f.write("TOP 10 LARGEST CLUSTERS\n")
            f.write("-"*80 + "\n")
            for i, cluster in enumerate(sorted_clusters[:10], 1):
                f.write(f"\nCluster {i} (Size: {len(cluster)}):\n")
                domains = sorted(list(cluster))[:10]  # Show first 10 domains
                for domain in domains:
                    f.write(f"  - {domain}\n")
                if len(cluster) > 10:
                    f.write(f"  ... and {len(cluster) - 10} more\n")

            f.write("\n" + "="*80 + "\n")
            f.write("END OF REPORT\n")
            f.write("="*80 + "\n")

        print(f"Saved summary report to: {output_path}")

    def generate_all_visualizations(self, clusters_json: str, extraction_report: str = None):
        """
        Generate all visualizations

        Args:
            clusters_json: Path to clusters JSON file
            extraction_report: Optional path to extraction report
        """
        print(f"\n{'='*80}")
        print("GENERATING VISUALIZATIONS")
        print(f"{'='*80}\n")

        # Load results
        clusters, statistics = self.load_results(clusters_json)

        # Create plots
        self.plot_cluster_size_distribution(clusters)
        self.plot_top_clusters(clusters)
        self.plot_size_categories(clusters)

        # Create summary report
        self.create_summary_report(clusters, statistics, extraction_report)

        print(f"\n{'='*80}")
        print("VISUALIZATION COMPLETE")
        print(f"{'='*80}")
        print(f"All visualizations saved to: {self.output_dir.absolute()}")


def main():
    """Main entry point for visualization"""
    import argparse

    parser = argparse.ArgumentParser(description='Visualize logo clustering results')
    parser.add_argument('--clusters', default='output/clusters.json',
                       help='Path to clusters JSON file')
    parser.add_argument('--extraction-report', default='output/extraction_report.json',
                       help='Path to extraction report JSON file')
    parser.add_argument('--output-dir', default='output',
                       help='Output directory for visualizations')

    args = parser.parse_args()

    visualizer = ClusterVisualizer(output_dir=args.output_dir)
    visualizer.generate_all_visualizations(args.clusters, args.extraction_report)


if __name__ == '__main__':
    main()
