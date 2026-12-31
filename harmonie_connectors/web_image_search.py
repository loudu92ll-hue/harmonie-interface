"""Recherche d’images Internet via l’API publique Wikimedia Commons."""
import re
import uuid
from pathlib import Path
from typing import Optional

import httpx


USER_AGENT = "Harmonie/1.0 (https://github.com/loudu92ll-hue/harmonie-interface)"


def clean_query(query: str) -> str:
    cleaned = re.sub(
        r"(?i)\b(montre|recherche|cherche|trouve|ouvre|image|images|photo|photos|internet|web)\b",
        " ",
        query,
    )
    cleaned = re.sub(r"(?i)\b(une|un|des|le|la|les|de|du|au|aux|sur|dans|en)\b", " ", cleaned)
    return " ".join(cleaned.split())


class WebImageSearch:
    def __init__(self, output_dir: Optional[Path] = None, timeout: float = 15.0):
        self.output_dir = Path(output_dir) if output_dir is not None else Path(__file__).parent.parent / "data" / "internet_images"
        self.timeout = timeout

    def _get(self, url: str, **kwargs):
        response = None
        for _ in range(2):
            response = httpx.get(
                url,
                headers={"User-Agent": USER_AGENT, "Accept": "*/*"},
                timeout=self.timeout,
                follow_redirects=True,
                **kwargs,
            )
            if getattr(response, "status_code", 200) not in {403, 429, 500, 502, 503, 504}:
                break
        return response

    def _wikimedia_pages(self, query: str) -> list:
        response = self._get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": 6,
                "gsrlimit": 5,
                "prop": "imageinfo",
                "iiprop": "url|mime",
                "iiurlwidth": 640,
                "format": "json",
            },
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        return sorted(pages.values(), key=lambda page: page.get("index", 999))

    def search(self, query: str) -> Optional[dict]:
        cleaned_query = clean_query(query) or query
        for search_query in (f"filetype:bitmap {cleaned_query}", cleaned_query):
            for page in self._wikimedia_pages(search_query):
                info = (page.get("imageinfo") or [{}])[0]
                url = info.get("thumburl") or info.get("url")
                if not url or not url.startswith(("https://", "http://")):
                    continue
                attachment = self._download(url, page.get("title", "Image Wikimedia Commons"))
                if attachment:
                    return attachment
        return None

    def _download(self, url: str, title: str) -> Optional[dict]:
        response = self._get(url)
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
