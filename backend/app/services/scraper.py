"""
Web Scraper Service
Extracts content and metadata from web pages
"""
import httpx
from bs4 import BeautifulSoup
from typing import Dict, Any, Optional
from datetime import datetime
from urllib.parse import urlparse
import re
from app.core.config import settings


class ScraperService:
    """Service for scraping web content"""
    
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }
    
    async def scrape(self, url: str) -> Dict[str, Any]:
        """
        Scrape content from a URL
        
        Returns:
            dict: {
                "title": str,
                "content": str,
                "publish_date": Optional[datetime],
                "author": Optional[str],
                "source": str,
                "domain": str
            }
        """
        try:
            async with httpx.AsyncClient(headers=self.headers, follow_redirects=True) as client:
                response = await client.get(url, timeout=15.0)
                
                if response.status_code != 200:
                    return self._empty_result(url)
                
                soup = BeautifulSoup(response.text, "lxml")
                
                # Extract domain
                parsed = urlparse(url)
                domain = parsed.netloc.lower()
                if domain.startswith("www."):
                    domain = domain[4:]
                
                # Extract title
                title = self._extract_title(soup)
                
                # Extract content
                content = self._extract_content(soup)
                
                # Extract metadata
                publish_date = self._extract_date(soup)
                author = self._extract_author(soup)
                source = self._extract_source(soup, domain)
                
                return {
                    "title": title,
                    "content": content,
                    "publish_date": publish_date,
                    "author": author,
                    "source": source,
                    "domain": domain,
                    "url": url
                }
                
        except Exception:
            return self._empty_result(url)
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        # Try Open Graph title first
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            return og_title["content"]
        
        # Try article title
        article_title = soup.find("article") or soup.find("main")
        if article_title:
            h1 = article_title.find("h1")
            if h1:
                return h1.get_text(strip=True)
        
        # Fallback to page title
        title = soup.find("title")
        if title:
            return title.get_text(strip=True)
        
        return ""
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """Extract main content from page"""
        # Remove unwanted elements
        for element in soup(["script", "style", "nav", "footer", "header", "aside", "iframe"]):
            element.decompose()
        
        # Try to find article content
        article = soup.find("article")
        if article:
            text = article.get_text(separator="\n", strip=True)
            return self._clean_text(text)
        
        # Try main content
        main = soup.find("main")
        if main:
            text = main.get_text(separator="\n", strip=True)
            return self._clean_text(text)
        
        # Try common content classes
        content_patterns = ["content", "article-body", "post-content", "entry-content", "story-body"]
        for pattern in content_patterns:
            content = soup.find(class_=lambda x: x and pattern in x.lower())
            if content:
                text = content.get_text(separator="\n", strip=True)
                return self._clean_text(text)
        
        # Fallback to body text
        body = soup.find("body")
        if body:
            text = body.get_text(separator="\n", strip=True)
            return self._clean_text(text)
        
        return ""
    
    def _extract_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """Extract publish date"""
        # Try meta tags
        date_patterns = [
            ("meta", {"property": "article:published_time"}),
            ("meta", {"name": "publication_date"}),
            ("meta", {"name": "date"}),
            ("meta", {"property": "og:updated_time"}),
        ]
        
        for tag, attrs in date_patterns:
            meta = soup.find(tag, attrs=attrs)
            if meta and meta.get("content"):
                try:
                    return datetime.fromisoformat(meta["content"].replace("Z", "+00:00"))
                except ValueError:
                    pass
        
        # Try time tag
        time_tag = soup.find("time")
        if time_tag and time_tag.get("datetime"):
            try:
                return datetime.fromisoformat(time_tag["datetime"].replace("Z", "+00:00"))
            except ValueError:
                pass
        
        return None
    
    def _extract_author(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract author name"""
        # Try meta tags
        author_patterns = [
            ("meta", {"name": "author"}),
            ("meta", {"property": "article:author"}),
        ]
        
        for tag, attrs in author_patterns:
            meta = soup.find(tag, attrs=attrs)
            if meta and meta.get("content"):
                return meta["content"]
        
        # Try author link
        author_link = soup.find("a", class_=lambda x: x and "author" in x.lower())
        if author_link:
            return author_link.get_text(strip=True)
        
        return None
    
    def _extract_source(self, soup: BeautifulSoup, domain: str) -> str:
        """Extract source name"""
        # Try Open Graph
        og_site = soup.find("meta", property="og:site_name")
        if og_site and og_site.get("content"):
            return og_site["content"]
        
        # Try application-name
        app_name = soup.find("meta", {"name": "application-name"})
        if app_name and app_name.get("content"):
            return app_name["content"]
        
        # Fallback to domain
        return domain.split(".")[0].capitalize()
    
    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r' {2,}', ' ', text)
        
        # Remove very short lines that are likely noise
        lines = [line.strip() for line in text.split("\n") if len(line.strip()) > 20]
        
        return "\n".join(lines)
    
    def _empty_result(self, url: str) -> Dict[str, Any]:
        """Return empty result"""
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        return {
            "title": "",
            "content": "",
            "publish_date": None,
            "author": None,
            "source": domain.split(".")[0] if domain else "Unknown",
            "domain": domain,
            "url": url
        }


# Singleton instance
scraper_service = ScraperService()
