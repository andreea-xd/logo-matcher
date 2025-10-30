"""
Logo Hasher Module
Creates perceptual hashes for logo images to enable similarity comparison
"""

import imagehash
from PIL import Image
from typing import Dict


class LogoHasher:
    """
    Creates multiple types of perceptual hashes for logos
    Uses multiple hashing algorithms for robust matching
    """

    def __init__(self, hash_size: int = 16):
        """
        Initialize the logo hasher

        Args:
            hash_size: Size of the hash (larger = more precise, but less fuzzy matching)
        """
        self.hash_size = hash_size

    def compute_hashes(self, image: Image.Image) -> Dict[str, imagehash.ImageHash]:
        """
        Compute multiple perceptual hashes for an image

        Args:
            image: PIL Image

        Returns:
            Dictionary with different hash types
        """
        # Ensure image is in correct format
        if image.mode != 'RGB':
            image = image.convert('RGB')

        hashes = {}

        try:
            # Average Hash - Fast, good for identical/near-identical images
            hashes['ahash'] = imagehash.average_hash(image, hash_size=self.hash_size)

            # Perceptual Hash - Better for similar images with modifications
            hashes['phash'] = imagehash.phash(image, hash_size=self.hash_size)

            # Difference Hash - Good for gradient/structural similarities
            hashes['dhash'] = imagehash.dhash(image, hash_size=self.hash_size)

            # Wavelet Hash - Good for images with different resolutions
            hashes['whash'] = imagehash.whash(image, hash_size=self.hash_size)

            # Color Hash - Captures color distribution
            hashes['colorhash'] = imagehash.colorhash(image)

        except Exception as e:
            # If any hash fails, return what we have
            pass

        return hashes

    @staticmethod
    def hamming_distance(hash1: imagehash.ImageHash, hash2: imagehash.ImageHash) -> int:
        """
        Calculate Hamming distance between two hashes

        Args:
            hash1: First hash
            hash2: Second hash

        Returns:
            Hamming distance (lower = more similar)
        """
        try:
            return hash1 - hash2
        except:
            return float('inf')

    def calculate_similarity(self, hashes1: Dict[str, imagehash.ImageHash],
                           hashes2: Dict[str, imagehash.ImageHash],
                           weights: Dict[str, float] = None,
                           early_exit: bool = True) -> float:
        """
        Calculate overall similarity between two sets of hashes
        Optimized with early exit for performance

        Args:
            hashes1: First set of hashes
            hashes2: Second set of hashes
            weights: Optional weights for different hash types
            early_exit: If True, exit early when images are clearly dissimilar

        Returns:
            Similarity score (0-1, where 1 is identical)
        """
        if weights is None:
            weights = {
                'ahash': 0.2,
                'phash': 0.3,
                'dhash': 0.2,
                'whash': 0.2,
                'colorhash': 0.1
            }

        total_similarity = 0.0
        total_weight = 0.0

        # Early exit optimization: check phash first (most important)
        # If phash shows very different images, skip the rest
        if early_exit and 'phash' in hashes1 and 'phash' in hashes2:
            try:
                phash_distance = self.hamming_distance(hashes1['phash'], hashes2['phash'])
                max_distance = self.hash_size * self.hash_size

                # If phash distance is very large (>70% of max), images are very different
                if phash_distance > max_distance * 0.7:
                    return 0.0
            except:
                pass

        # Priority order: phash, ahash, dhash, whash, colorhash
        hash_order = ['phash', 'ahash', 'dhash', 'whash', 'colorhash']

        for hash_type in hash_order:
            if hash_type in hashes1 and hash_type in hashes2 and hash_type in weights:
                try:
                    # Calculate normalized distance
                    distance = self.hamming_distance(hashes1[hash_type], hashes2[hash_type])

                    # Normalize based on hash size
                    if hash_type == 'colorhash':
                        max_distance = 9  # Color hash is 3x3
                    else:
                        max_distance = self.hash_size * self.hash_size

                    # Convert distance to similarity (0-1 scale)
                    similarity = 1.0 - (min(distance, max_distance) / max_distance)

                    total_similarity += similarity * weights[hash_type]
                    total_weight += weights[hash_type]
                except:
                    continue

        if total_weight > 0:
            return total_similarity / total_weight
        return 0.0
