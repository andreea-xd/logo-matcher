"""
Logo Clusterer Module
Groups similar logos without using traditional ML clustering algorithms
Uses graph-based approach with connected components
"""

import networkx as nx
from typing import List, Dict, Set, Tuple
from collections import defaultdict
import json


class LogoClusterer:
    """
    Clusters logos using graph-based connected components
    No ML algorithms (DBSCAN, k-means) used - purely algorithmic approach
    """

    def __init__(self, similarity_threshold: float = 0.85):
        """
        Initialize the clusterer

        Args:
            similarity_threshold: Threshold for considering two logos similar (0-1)
        """
        self.similarity_threshold = similarity_threshold
        self.graph = nx.Graph()

    def add_logo(self, logo_id: str, metadata: Dict = None):
        """
        Add a logo node to the graph

        Args:
            logo_id: Unique identifier for the logo
            metadata: Optional metadata to store with the logo
        """
        self.graph.add_node(logo_id, **(metadata or {}))

    def add_similarity(self, logo_id1: str, logo_id2: str, similarity: float):
        """
        Add a similarity edge between two logos

        Args:
            logo_id1: First logo ID
            logo_id2: Second logo ID
            similarity: Similarity score (0-1)
        """
        if similarity >= self.similarity_threshold:
            self.graph.add_edge(logo_id1, logo_id2, weight=similarity)

    def build_similarity_graph(self, logos: List[str],
                              similarity_matrix: Dict[Tuple[str, str], float]):
        """
        Build a graph from similarity scores

        Args:
            logos: List of logo IDs
            similarity_matrix: Dictionary mapping (logo1, logo2) to similarity score
        """
        # Add all logos as nodes
        for logo in logos:
            self.add_logo(logo)

        # Add edges for similar logos
        for (logo1, logo2), similarity in similarity_matrix.items():
            self.add_similarity(logo1, logo2, similarity)

    def cluster_by_connected_components(self) -> List[Set[str]]:
        """
        Cluster logos using connected components algorithm
        This is a non-ML approach that groups nodes connected by similarity edges

        Returns:
            List of clusters (each cluster is a set of logo IDs)
        """
        # Find connected components
        components = list(nx.connected_components(self.graph))

        # Sort clusters by size (largest first)
        components.sort(key=len, reverse=True)

        return components

    def get_cluster_statistics(self, clusters: List[Set[str]]) -> Dict:
        """
        Get statistics about the clustering result

        Args:
            clusters: List of clusters

        Returns:
            Dictionary with statistics
        """
        cluster_sizes = [len(cluster) for cluster in clusters]

        stats = {
            'total_clusters': len(clusters),
            'total_logos': sum(cluster_sizes),
            'largest_cluster_size': max(cluster_sizes) if cluster_sizes else 0,
            'smallest_cluster_size': min(cluster_sizes) if cluster_sizes else 0,
            'average_cluster_size': sum(cluster_sizes) / len(cluster_sizes) if cluster_sizes else 0,
            'singleton_clusters': sum(1 for size in cluster_sizes if size == 1),
            'multi_logo_clusters': sum(1 for size in cluster_sizes if size > 1),
            'cluster_size_distribution': self._get_size_distribution(cluster_sizes)
        }

        return stats

    def _get_size_distribution(self, cluster_sizes: List[int]) -> Dict[str, int]:
        """Get distribution of cluster sizes"""
        distribution = defaultdict(int)

        for size in cluster_sizes:
            if size == 1:
                distribution['size_1_singleton'] += 1
            elif size <= 5:
                distribution[f'size_2_to_5'] += 1
            elif size <= 10:
                distribution['size_6_to_10'] += 1
            elif size <= 20:
                distribution['size_11_to_20'] += 1
            elif size <= 50:
                distribution['size_21_to_50'] += 1
            else:
                distribution['size_50_plus'] += 1

        return dict(distribution)

    def export_clusters(self, clusters: List[Set[str]], output_file: str):
        """
        Export clusters to a JSON file

        Args:
            clusters: List of clusters
            output_file: Output file path
        """
        # Convert sets to lists for JSON serialization
        clusters_data = {
            'clusters': [
                {
                    'cluster_id': i,
                    'size': len(cluster),
                    'domains': sorted(list(cluster))
                }
                for i, cluster in enumerate(clusters)
            ],
            'statistics': self.get_cluster_statistics(clusters)
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(clusters_data, f, indent=2, ensure_ascii=False)

    def export_clusters_csv(self, clusters: List[Set[str]], output_file: str):
        """
        Export clusters to a CSV file (domain,cluster_id format)

        Args:
            clusters: List of clusters
            output_file: Output CSV file path
        """
        import csv

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['domain', 'cluster_id', 'cluster_size'])

            for cluster_id, cluster in enumerate(clusters):
                cluster_size = len(cluster)
                for domain in sorted(cluster):
                    writer.writerow([domain, cluster_id, cluster_size])
