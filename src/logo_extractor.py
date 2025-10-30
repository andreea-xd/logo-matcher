"""
Logo Extractor Module
Extracts logos from websites using multiple strategies to achieve >97% success rate
"""

import requests
from bs4 import BeautifulSoup
from PIL import Image
from io import BytesIO
import time
from typing import Optional, Tuple, List, Dict
from urllib.parse import urljoin, urlparse
import re
from pathlib import Path
import hashlib


class LogoExtractor:
    """
    Extracts logos from websites using multiple fallback strategies
    """

    def __init__(self, timeout: int = 5, user_agent: str = None):
        """
        Initialize the logo extractor

        Args:
            timeout: Request timeout in seconds (default 5s for faster processing)
            user_agent: Custom user agent string
        """
        self.timeout = timeout
        self.user_agent = user_agent or (
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
            '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        )
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': self.user_agent})

    def extract_logo(self, domain: str) -> Optional[Tuple[Image.Image, str, str]]:
        """
        Extract logo from a domain using multiple strategies

        Args:
            domain: Website domain (e.g., 'example.com')

        Returns:
            Tuple of (PIL Image, logo_url, extraction_method) or None if failed
        """
        # Ensure domain has protocol
        if not domain.startswith(('http://', 'https://')):
            urls_to_try = [f'https://{domain}', f'http://{domain}']
        else:
            urls_to_try = [domain]

        for url in urls_to_try:
            try:
                # Strategy 1: Check common logo locations first (fastest)
                logo_result = self._try_common_locations(url, domain)
                if logo_result:
                    return logo_result

                # Strategy 2: Parse HTML for logo elements
                logo_result = self._parse_html_for_logo(url)
                if logo_result:
                    return logo_result

                # Strategy 3: Try favicon as fallback
                logo_result = self._try_favicon(url)
                if logo_result:
                    return logo_result

                # Strategy 4: Try Clearbit API
                logo_result = self._try_clearbit_api(domain)
                if logo_result:
                    return logo_result

                # Strategy 5: Try Google Favicon Service
                logo_result = self._try_google_favicon(domain)
                if logo_result:
                    return logo_result

                # Strategy 6: Try Brandfetch API
                logo_result = self._try_brandfetch_api(domain)
                if logo_result:
                    return logo_result

            except Exception as e:
                continue

        return None

    def _try_common_locations(self, base_url: str, domain: str) -> Optional[Tuple[Image.Image, str, str]]:
        """
        Try common logo file locations

        Args:
            base_url: Base URL of the website
            domain: Domain name

        Returns:
            Tuple of (image, url, method) or None
        """
        common_paths = [
            '/logo.png',
            '/logo.svg',
            '/logo.jpg',
            '/images/logo.png',
            '/images/logo.svg',
            '/images/logo.jpg',
            '/img/logo.png',
            '/img/logo.svg',
            '/img/logo.jpg',
            '/assets/logo.png',
            '/assets/logo.svg',
            '/assets/images/logo.png',
            '/static/logo.png',
            '/static/logo.svg',
            '/static/images/logo.png',
            '/media/logo.png',
            '/content/logo.png',
            '/wp-content/uploads/logo.png',
            '/wp-content/themes/*/logo.png',
            '/skin/frontend/default/default/images/logo.png',
            '/skin/frontend/default/default/images/logo.svg',
        ]

        for path in common_paths:
            logo_url = urljoin(base_url, path)
            try:
                image = self._download_image(logo_url)
                if image and self._is_valid_logo(image):
                    return (image, logo_url, 'common_location')
            except:
                continue

        return None

    def _parse_html_for_logo(self, url: str) -> Optional[Tuple[Image.Image, str, str]]:
        """
        Parse HTML to find logo using various selectors and heuristics

        Args:
            url: Website URL

        Returns:
            Tuple of (image, url, method) or None
        """
        try:
            response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')

            # Get the final URL after redirects
            final_url = response.url

            # Strategy 2a: Look for images with logo-related attributes
            logo_candidates = []

            # Check meta tags (Open Graph, Twitter Card)
            og_image = soup.find('meta', property='og:image')
            if og_image and og_image.get('content'):
                logo_candidates.append((og_image.get('content'), 'og_image', 10))

            twitter_image = soup.find('meta', {'name': 'twitter:image'})
            if twitter_image and twitter_image.get('content'):
                logo_candidates.append((twitter_image.get('content'), 'twitter_image', 9))

            # Check for images with logo in class/id/alt
            logo_patterns = [
                r'logo',
                r'brand',
                r'site-logo',
                r'header-logo',
                r'navbar-brand',
                r'company-logo'
            ]

            pattern_regex = re.compile('|'.join(logo_patterns), re.IGNORECASE)

            # Find img tags with logo-related attributes
            for img in soup.find_all('img'):
                score = 0
                img_src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')

                if not img_src:
                    continue

                # Check various attributes
                for attr in ['class', 'id', 'alt', 'title']:
                    attr_value = img.get(attr, '')
                    if isinstance(attr_value, list):
                        attr_value = ' '.join(attr_value)
                    if pattern_regex.search(str(attr_value)):
                        score += 5

                # Check if in header/nav
                parent_tags = [p.name for p in img.parents]
                if 'header' in parent_tags or 'nav' in parent_tags:
                    score += 3

                # Check src/alt for logo keywords
                if pattern_regex.search(img_src) or pattern_regex.search(img.get('alt', '')):
                    score += 4

                if score > 0:
                    logo_candidates.append((img_src, 'html_parsing', score))

            # Check SVG elements
            for svg in soup.find_all('svg'):
                for attr in ['class', 'id']:
                    attr_value = svg.get(attr, '')
                    if isinstance(attr_value, list):
                        attr_value = ' '.join(attr_value)
                    if pattern_regex.search(str(attr_value)):
                        # Try to convert SVG to image
                        svg_str = str(svg)
                        logo_candidates.append((f"data:image/svg+xml,{svg_str}", 'svg_element', 7))

            # Check for link tags (like favicon, but sometimes used for logos)
            for link in soup.find_all('link', rel=re.compile(r'icon|logo|apple-touch-icon', re.I)):
                href = link.get('href')
                if href:
                    logo_candidates.append((href, 'link_tag', 6))

            # Sort by score (descending)
            logo_candidates.sort(key=lambda x: x[2], reverse=True)

            # Try each candidate
            for img_url, method, score in logo_candidates:
                try:
                    # Resolve relative URLs
                    full_url = urljoin(final_url, img_url)

                    # Skip data URIs for SVG (would need special handling)
                    if img_url.startswith('data:image/svg'):
                        continue

                    image = self._download_image(full_url)
                    if image and self._is_valid_logo(image):
                        return (image, full_url, method)
                except:
                    continue

            # Strategy 2b: If no logo found, try to find the largest image in header
            header = soup.find(['header', 'nav'])
            if header:
                images = header.find_all('img')
                if images:
                    # Try first image in header as last resort
                    img_src = images[0].get('src') or images[0].get('data-src')
                    if img_src:
                        full_url = urljoin(final_url, img_src)
                        image = self._download_image(full_url)
                        if image and self._is_valid_logo(image):
                            return (image, full_url, 'header_first_image')

        except Exception as e:
            pass

        return None

    def _download_image(self, url: str, max_size_mb: int = 5) -> Optional[Image.Image]:
        """
        Download and open an image from URL

        Args:
            url: Image URL
            max_size_mb: Maximum file size in MB

        Returns:
            PIL Image or None
        """
        try:
            response = self.session.get(
                url,
                timeout=self.timeout,
                stream=True,
                allow_redirects=True
            )
            response.raise_for_status()

            # Check content length
            content_length = response.headers.get('content-length')
            if content_length and int(content_length) > max_size_mb * 1024 * 1024:
                return None

            # Read content
            content = response.content

            # Try to open as image
            image = Image.open(BytesIO(content))

            # Convert to RGB if needed
            if image.mode in ('RGBA', 'LA', 'P'):
                # Create white background
                background = Image.new('RGB', image.size, (255, 255, 255))
                if image.mode == 'P':
                    image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1] if image.mode in ('RGBA', 'LA') else None)
                image = background
            elif image.mode != 'RGB':
                image = image.convert('RGB')

            return image

        except Exception as e:
            return None

    def _is_valid_logo(self, image: Image.Image,
                       min_size: int = 16,
                       max_size: int = 2000,
                       min_ratio: float = 0.2,
                       max_ratio: float = 10.0) -> bool:
        """
        Check if an image is likely to be a valid logo

        Args:
            image: PIL Image
            min_size: Minimum width/height in pixels
            max_size: Maximum width/height in pixels
            min_ratio: Minimum aspect ratio
            max_ratio: Maximum aspect ratio

        Returns:
            True if image appears to be a valid logo
        """
        try:
            width, height = image.size

            # Check size constraints
            if width < min_size or height < min_size:
                return False

            if width > max_size or height > max_size:
                return False

            # Check aspect ratio (logos are typically not too elongated)
            ratio = width / height
            if ratio < min_ratio or ratio > max_ratio:
                return False

            # Check if image is not all white or all black
            extrema = image.convert('L').getextrema()
            if extrema[0] == extrema[1]:  # All pixels are the same color
                return False

            return True

        except Exception:
            return False

    def _try_favicon(self, base_url: str) -> Optional[Tuple[Image.Image, str, str]]:
        """
        Try to get favicon as fallback logo

        Args:
            base_url: Base URL of the website

        Returns:
            Tuple of (image, url, method) or None
        """
        favicon_paths = [
            '/favicon.ico',
            '/favicon.png',
            '/apple-touch-icon.png',
            '/apple-touch-icon-precomposed.png',
            '/android-chrome-192x192.png',
            '/android-chrome-512x512.png',
        ]

        for path in favicon_paths:
            try:
                favicon_url = urljoin(base_url, path)
                image = self._download_image(favicon_url)

                # Favicons are usually small, so relax size requirements
                if image and image.size[0] >= 16 and image.size[1] >= 16:
                    # Resize if too small for hashing
                    if image.size[0] < 32 or image.size[1] < 32:
                        image = image.resize((64, 64), Image.LANCZOS)
                    return (image, favicon_url, 'favicon')
            except:
                continue

        return None

    def _try_clearbit_api(self, domain: str) -> Optional[Tuple[Image.Image, str, str]]:
        """
        Try Clearbit Logo API
        Free API for company logos

        Args:
            domain: Domain name

        Returns:
            Tuple of (image, url, method) or None
        """
        try:
            # Remove protocol if present
            clean_domain = domain.replace('https://', '').replace('http://', '').split('/')[0]

            # Clearbit Logo API
            clearbit_url = f'https://logo.clearbit.com/{clean_domain}'

            image = self._download_image(clearbit_url)
            if image and self._is_valid_logo(image):
                return (image, clearbit_url, 'clearbit_api')
        except:
            pass

        return None

    def _try_google_favicon(self, domain: str) -> Optional[Tuple[Image.Image, str, str]]:
        """
        Try Google Favicon Service
        Google's favicon service with good coverage

        Args:
            domain: Domain name

        Returns:
            Tuple of (image, url, method) or None
        """
        try:
            # Remove protocol if present
            clean_domain = domain.replace('https://', '').replace('http://', '').split('/')[0]

            # Google Favicon Service (multiple sizes)
            for size in [128, 64, 32]:
                google_url = f'https://www.google.com/s2/favicons?domain={clean_domain}&sz={size}'

                image = self._download_image(google_url)
                if image and image.size[0] >= 32 and image.size[1] >= 32:
                    # Resize if needed
                    if image.size[0] < 64 or image.size[1] < 64:
                        image = image.resize((64, 64), Image.LANCZOS)
                    return (image, google_url, 'google_favicon')
        except:
            pass

        return None

    def _try_brandfetch_api(self, domain: str) -> Optional[Tuple[Image.Image, str, str]]:
        """
        Try Brandfetch API
        Free tier available for logo fetching

        Args:
            domain: Domain name

        Returns:
            Tuple of (image, url, method) or None
        """
        try:
            # Remove protocol if present
            clean_domain = domain.replace('https://', '').replace('http://', '').split('/')[0]

            # Brandfetch API (no auth needed for basic)
            brandfetch_url = f'https://api.brandfetch.io/v2/brands/{clean_domain}'

            # Try to get brand info
            response = self.session.get(brandfetch_url, timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()

                # Try to extract logo URL from response
                logo_url = None
                if 'logos' in data and len(data['logos']) > 0:
                    logo_url = data['logos'][0].get('formats', [{}])[0].get('src')
                elif 'logo' in data:
                    logo_url = data['logo']

                if logo_url:
                    image = self._download_image(logo_url)
                    if image and self._is_valid_logo(image):
                        return (image, logo_url, 'brandfetch_api')
        except:
            pass

        return None

    def get_domain_hash(self, domain: str) -> str:
        """
        Get a hash for a domain to use as filename

        Args:
            domain: Domain name

        Returns:
            Hash string
        """
        return hashlib.md5(domain.encode()).hexdigest()[:16]
