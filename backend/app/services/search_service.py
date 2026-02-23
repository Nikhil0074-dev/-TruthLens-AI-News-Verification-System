"""
Search Service
Handles web searches using Brave Search and News API
"""
import httpx
from typing import List, Dict, Any, Optional
from app.core.config import settings


class SearchResult:
    """Represents a search result"""
    def __init__(self, title: str, url: str, description: str = "", source: str = ""):
        self.title = title
        self.url = url
        self.description = description
        self.source = source


class SearchService:
    """Service for performing web searches"""
    
    def __init__(self):
        self.brave_api_key = settings.BRAVE_API_KEY
        self.news_api_key = settings.NEWS_API_KEY
    
    async def search(self, query: str, count: int = 10) -> List[SearchResult]:
        """
        Perform a web search
        
        Args:
            query: Search query
            count: Number of results to return
            
        Returns:
            List of search results
        """
        results = []
        
        # Try Brave Search first
        if self.brave_api_key:
            brave_results = await self._brave_search(query, count)
            results.extend(brave_results)
        
        # Try News API if we don't have enough results
        if len(results) < count and self.news_api_key:
            news_results = await self._news_api_search(query, count - len(results))
            results.extend(news_results)
        
        # Fallback to DuckDuckGo if no API keys
        if not results:
            results = await self._duckduckgo_search(query, count)
        
        return results
    
    async def _brave_search(self, query: str, count: int) -> List[SearchResult]:
        """Search using Brave Search API"""
        url = "https://api.search.brave.com/res/v1/web/search"
        headers = {
            "X-Subscription-Token": self.brave_api_key,
            "Accept": "application/json"
        }
        params = {
            "q": query,
            "count": min(count, 20)
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, headers=headers, params=params, timeout=10.0)
                
                if response.status_code == 200:
                    data = response.json()
                    results = []
                    
                    for item in data.get("web", {}).get("results", []):
                        results.append(SearchResult(
                            title=item.get("title", ""),
                            url=item.get("url", ""),
                            description=item.get("description", ""),
                            source=item.get("source", "")
                        ))
                    
                    return results
        except Exception:
            pass
        
        return []
    
    async def _news_api_search(self, query: str, count: int) -> List[SearchResult]:
        """Search using News API"""
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "pageSize": count,
            "sortBy": "relevancy",
            "apiKey": self.news_api_key
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=10.0)
                
                if response.status_code == 200:
                    data = response.json()
                    results = []
                    
                    for article in data.get("articles", []):
                        results.append(SearchResult(
                            title=article.get("title", ""),
                            url=article.get("url", ""),
                            description=article.get("description", ""),
                            source=article.get("source", {}).get("name", "")
                        ))
                    
                    return results
        except Exception:
            pass
        
        return []
    
    async def _duckduckgo_search(self, query: str, count: int) -> List[SearchResult]:
        """Fallback search using DuckDuckGo HTML"""
        url = "https://html.duckduckgo.com/html/"
        data = {"q": query, "b": count}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, data=data, timeout=10.0)
                
                if response.status_code == 200:
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(response.text, "html.parser")
                    results = []
                    
                    for result in soup.select(".result"):
                        title_elem = result.select_one(".result__title")
                        link_elem = result.select_one(".result__url")
                        
                        if title_elem and link_elem:
                            results.append(SearchResult(
                                title=title_elem.get_text(strip=True),
                                url=link_elem.get_text(strip=True),
                                description=result.select_one(".result__snippet", "").get_text(strip=True) if result.select_one(".result__snippet") else ""
                            ))
                    
                    return results[:count]
        except Exception:
            pass
        
        return []


# Singleton instance
search_service = SearchService()
