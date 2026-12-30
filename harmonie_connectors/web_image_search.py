"""Recherche d’images Internet via l’API publique Wikimedia Commons."""
import uuid
from pathlib import Path
from typing import Optional

import httpx


class WebImageSearch:
    def __init__(self, output_dir: Optional[Path] = None, timeout: float = 15.0):
        self.output_dir = Path(output_dir) if output_dir is not None else Path(__file__).parent.parent / "data" / "internet_images"
        self.timeout = timeout

    def search(self, query: str) -> Optional[dict]:
        response = httpx.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": f"filetype:bitmap {query}",
                "gsrnamespace": 6,
                "gsrlimit": 3,
                "prop": "imageinfo",
                "iiprop": "url|mime",
                "iiurlwidth": 640,
                "format": "json",
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        ordered_pages = sorted(pages.values(), key=lambda page: page.get("index", 999))
        for page in ordered_pages:
            info = (page.get("imageinfo") or [{}])[0]
            url = info.get("thumburl") or info.get("url")
            if not url or not url.startswith(("https://", "http://")):
                continue
            attachment = self._download(url, page.get("title", "Image Wikimedia Commons"))
            if attachment:
                return attachment
        return None

    def _download(self, url: str, title: str) -> Optional[dict]:
        response = httpx.get(url, timeout=self.timeout, follow_redirects=True)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "").split(";", 1)[0].casefold()
        suffix = {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/gif": ".gif",
            "image/webp": ".webp",
        }.get(content_type)
        if suffix is None or len(response.content) > 5 * 1024 * 1024:
            return None
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / f"{uuid.uuid4().hex}{suffix}"
        path.write_bytes(response.content)
        return {
            "type": "image",
            "path": str(path),
            "url": url,
            "title": title,
            "source": "Wikimedia Commons",
        }
