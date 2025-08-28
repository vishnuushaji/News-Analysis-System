"""
Web scraping service for news content
"""
import asyncio
import aiohttp
import trafilatura
from typing import List, Optional, Dict, Any
from datetime import datetime
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import logging
import hashlib
from models.news_models import NewsArticle, NewsSource
from config import settings

logger = logging.getLogger(__name__)

class ScraperService:
    """News scraping service"""
    
    def __init__(self):
        self.session = None
        self.headers = {
            'User-Agent': settings.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    async def __aenter__(self):
        """Async context manager entry"""
        connector = aiohttp.TCPConnector(limit=settings.max_concurrent_requests)
        timeout = aiohttp.ClientTimeout(total=settings.request_timeout)
        self.session = aiohttp.ClientSession(
            headers=self.headers,
            connector=connector,
            timeout=timeout
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    def generate_article_id(self, url: str, title: str) -> str:
        """Generate unique ID for article"""
        content = f"{url}_{title}"
        return hashlib.md5(content.encode()).hexdigest()
    
    async def fetch_page(self, url: str) -> Optional[str]:
        """Fetch webpage content"""
        try:
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    logger.warning(f"Failed to fetch {url}: Status {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            return None
    
    def extract_article_links(self, html: str, base_url: str) -> List[str]:
        """Extract article links from news homepage"""
        soup = BeautifulSoup(html, 'html.parser')
        links = []
        
        # Common selectors for article links
        selectors = [
            'a[href*="/article/"]',
            'a[href*="/news/"]',
            'a[href*="/story/"]',
            'article a',
            '.article-link',
            '.news-link',
            'h1 a, h2 a, h3 a'  # Headlines
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                href = element.get('href')
                if href:
                    full_url = urljoin(base_url, href)
                    if self.is_valid_article_url(full_url):
                        links.append(full_url)
        
        # Remove duplicates and limit
        return list(set(links))[:20]  # Limit to 20 articles per source
    
    def is_valid_article_url(self, url: str) -> bool:
        """Check if URL looks like a valid article"""
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        # Skip certain types of URLs
        skip_patterns = [
            '/video/', '/live/', '/sport/', '/weather/',
            '/tag/', '/category/', '/author/', '/search/',
            '.pdf', '.jpg', '.png', '.gif'
        ]
        
        for pattern in skip_patterns:
            if pattern in path:
                return False
        
        return True
    
    def extract_article_content(self, html: str, url: str) -> Optional[NewsArticle]:
        """Extract article content using trafilatura"""
        try:
            # Extract main content
            text_content = trafilatura.extract(html)
            if not text_content or len(text_content.strip()) < 100:
                return None
            
            # Extract metadata
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract title
            title_elem = (
                soup.find('h1') or
                soup.find('title') or
                soup.find('meta', property='og:title')
            )
            
            if title_elem:
                if title_elem.name == 'meta':
                    title = title_elem.get('content', '')
                else:
                    title = title_elem.get_text(strip=True)
            else:
                title = "No title found"
            
            # Extract source
            source = urlparse(url).netloc
            
            # Generate article ID
            article_id = self.generate_article_id(url, title)
            
            return NewsArticle(
                id=article_id,
                title=title,
                content=text_content,
                url=url,
                source=source,
                scraped_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {str(e)}")
            return None
    
    async def scrape_source(self, source_url: str) -> List[NewsArticle]:
        """Scrape articles from a news source"""
        articles = []
        
        try:
            # Fetch homepage
            html = await self.fetch_page(source_url)
            if not html:
                return articles
            
            # Extract article links
            article_links = self.extract_article_links(html, source_url)
            logger.info(f"Found {len(article_links)} article links from {source_url}")
            
            # Scrape individual articles
            for link in article_links:
                article_html = await self.fetch_page(link)
                if article_html:
                    article = self.extract_article_content(article_html, link)
                    if article:
                        articles.append(article)
                        logger.info(f"Scraped article: {article.title[:50]}...")
                
                # Add delay to be respectful
                await asyncio.sleep(1)
        
        except Exception as e:
            logger.error(f"Error scraping source {source_url}: {str(e)}")
        
        return articles
    
    async def scrape_sources(self, sources: List[str]) -> List[NewsArticle]:
        """Scrape multiple news sources concurrently"""
        all_articles = []
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(settings.max_concurrent_requests)
        
        async def scrape_with_semaphore(source):
            async with semaphore:
                return await self.scrape_source(source)
        
        # Execute scraping tasks
        tasks = [scrape_with_semaphore(source) for source in sources]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, list):
                all_articles.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"Scraping task failed: {str(result)}")
        
        logger.info(f"Total articles scraped: {len(all_articles)}")
        return all_articles

# Convenience function for external use
async def scrape_news_sources(sources: List[str] = None) -> List[NewsArticle]:
    """Scrape news from specified sources"""
    if not sources:
        sources = settings.default_sources
    
    async with ScraperService() as scraper:
        return await scraper.scrape_sources(sources)
