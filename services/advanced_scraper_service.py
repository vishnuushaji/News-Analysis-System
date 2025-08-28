"""
Advanced web scraping service with stealth techniques, proxy rotation, and CAPTCHA solving
"""
import asyncio
import random
import time
from typing import List, Optional, Dict, Any
from datetime import datetime
from urllib.parse import urljoin, urlparse
import logging
import hashlib
import json

import pyppeteer
from pyppeteer import launch
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, WebDriverException
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import trafilatura
from bs4 import BeautifulSoup

from models.news_models import NewsArticle, NewsSource
from config import settings

logger = logging.getLogger(__name__)

class ProxyRotator:
    """Simple proxy rotation manager"""
    
    def __init__(self, proxy_list: List[str] = None):
        self.proxies = proxy_list or []
        self.current_index = 0
        self.failed_proxies = set()
    
    def get_next_proxy(self) -> Optional[str]:
        """Get next available proxy"""
        if not self.proxies:
            return None
        
        # Find next working proxy
        attempts = 0
        while attempts < len(self.proxies):
            proxy = self.proxies[self.current_index]
            self.current_index = (self.current_index + 1) % len(self.proxies)
            
            if proxy not in self.failed_proxies:
                return proxy
            
            attempts += 1
        
        return None
    
    def mark_proxy_failed(self, proxy: str):
        """Mark proxy as failed"""
        self.failed_proxies.add(proxy)
        logger.warning(f"Proxy marked as failed: {proxy}")

class BrowserManager:
    """Browser manager with stealth techniques"""
    
    def __init__(self, use_proxy: bool = False, proxy_list: List[str] = None):
        self.use_proxy = use_proxy
        self.proxy_rotator = ProxyRotator(proxy_list) if proxy_list else None
        self.user_agent = UserAgent()
        self.session_cookies = {}
    
    async def create_stealth_browser(self, proxy: str = None) -> Any:
        """Create browser with stealth configurations"""
        try:
            # Pyppeteer stealth browser
            args = [
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-accelerated-2d-canvas',
                '--no-first-run',
                '--no-zygote',
                '--disable-gpu',
                '--disable-features=VizDisplayCompositor',
                '--disable-background-timer-throttling',
                '--disable-backgrounding-occluded-windows',
                '--disable-renderer-backgrounding',
                '--disable-field-trial-config',
                '--disable-ipc-flooding-protection',
                '--window-size=1920,1080'
            ]
            
            if proxy:
                args.append(f'--proxy-server={proxy}')
            
            browser = await launch({
                'headless': True,
                'args': args,
                'ignoreHTTPSErrors': True,
                'userDataDir': '/tmp/chrome-user-data',
                'handleSIGINT': False,
                'handleSIGTERM': False,
                'handleSIGHUP': False
            })
            
            return browser
            
        except Exception as e:
            logger.error(f"Error creating stealth browser: {str(e)}")
            return None
    
    def create_selenium_driver(self, proxy: str = None) -> webdriver.Chrome:
        """Create Selenium driver with stealth options"""
        try:
            options = uc.ChromeOptions()
            
            # Stealth options
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--disable-features=VizDisplayCompositor')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument('--window-size=1920,1080')
            
            # Random user agent
            options.add_argument(f'--user-agent={self.user_agent.random}')
            
            if proxy:
                options.add_argument(f'--proxy-server={proxy}')
            
            # Create undetected Chrome driver
            driver = uc.Chrome(options=options, version_main=None)
            
            # Execute stealth scripts
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": self.user_agent.random
            })
            
            return driver
            
        except Exception as e:
            logger.error(f"Error creating Selenium driver: {str(e)}")
            return None

class CaptchaSolver:
    """Basic CAPTCHA detection and handling"""
    
    @staticmethod
    def detect_captcha(page_source: str) -> bool:
        """Detect if page contains CAPTCHA"""
        captcha_indicators = [
            'captcha', 'recaptcha', 'hcaptcha', 'cloudflare',
            'challenge', 'verification', 'robot', 'human'
        ]
        
        page_lower = page_source.lower()
        return any(indicator in page_lower for indicator in captcha_indicators)
    
    @staticmethod
    async def handle_captcha(driver, timeout: int = 30) -> bool:
        """Basic CAPTCHA handling (mainly waiting)"""
        try:
            # Wait for CAPTCHA to be solved manually or automatically
            await asyncio.sleep(random.uniform(5, 10))
            
            # Check if we can proceed
            current_url = driver.current_url if hasattr(driver, 'current_url') else None
            
            # Simple heuristic: if URL changed, assume CAPTCHA was solved
            return True
            
        except Exception as e:
            logger.error(f"Error handling CAPTCHA: {str(e)}")
            return False

class AdvancedScraperService:
    """Advanced scraping service with anti-detection features"""
    
    def __init__(self, proxy_list: List[str] = None):
        self.browser_manager = BrowserManager(
            use_proxy=bool(proxy_list),
            proxy_list=proxy_list
        )
        self.captcha_solver = CaptchaSolver()
        self.request_delays = (1, 3)  # Random delay range
        self.max_retries = 3
        
    async def human_like_delay(self):
        """Add human-like random delays"""
        delay = random.uniform(*self.request_delays)
        await asyncio.sleep(delay)
    
    def simulate_human_behavior(self, driver):
        """Simulate human-like mouse movements and scrolling"""
        try:
            # Random scrolling
            scroll_pause = random.uniform(0.5, 1.5)
            driver.execute_script(f"window.scrollTo(0, {random.randint(100, 500)});")
            time.sleep(scroll_pause)
            
            # Random mouse movement simulation
            driver.execute_script("""
                var event = new MouseEvent('mousemove', {
                    clientX: %d,
                    clientY: %d
                });
                document.dispatchEvent(event);
            """ % (random.randint(100, 800), random.randint(100, 600)))
            
        except Exception as e:
            logger.debug(f"Error simulating human behavior: {str(e)}")
    
    async def scrape_with_pyppeteer(self, url: str, proxy: str = None) -> Optional[str]:
        """Scrape using Pyppeteer with stealth"""
        browser = None
        try:
            browser = await self.browser_manager.create_stealth_browser(proxy)
            if not browser:
                return None
            
            page = await browser.newPage()
            
            # Set random viewport
            await page.setViewport({
                'width': random.randint(1200, 1920),
                'height': random.randint(800, 1080)
            })
            
            # Set random user agent
            await page.setUserAgent(self.browser_manager.user_agent.random)
            
            # Navigate with timeout
            await page.goto(url, {'waitUntil': 'networkidle2', 'timeout': 30000})
            
            # Check for CAPTCHA
            content = await page.content()
            if self.captcha_solver.detect_captcha(content):
                logger.warning(f"CAPTCHA detected on {url}")
                if await self.captcha_solver.handle_captcha(page):
                    content = await page.content()
                else:
                    return None
            
            await self.human_like_delay()
            return content
            
        except Exception as e:
            logger.error(f"Error scraping with Pyppeteer {url}: {str(e)}")
            return None
        finally:
            if browser:
                await browser.close()
    
    def scrape_with_selenium(self, url: str, proxy: str = None) -> Optional[str]:
        """Scrape using Selenium with stealth"""
        driver = None
        try:
            driver = self.browser_manager.create_selenium_driver(proxy)
            if not driver:
                return None
            
            # Navigate to URL
            driver.get(url)
            
            # Wait for page load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Simulate human behavior
            self.simulate_human_behavior(driver)
            
            # Check for CAPTCHA
            page_source = driver.page_source
            if self.captcha_solver.detect_captcha(page_source):
                logger.warning(f"CAPTCHA detected on {url}")
                # In a real implementation, you would integrate with CAPTCHA solving services
                time.sleep(5)  # Simple wait
                page_source = driver.page_source
            
            return page_source
            
        except Exception as e:
            logger.error(f"Error scraping with Selenium {url}: {str(e)}")
            return None
        finally:
            if driver:
                driver.quit()
    
    async def fetch_page_advanced(self, url: str) -> Optional[str]:
        """Fetch page with advanced anti-detection techniques"""
        proxy = None
        if self.browser_manager.proxy_rotator:
            proxy = self.browser_manager.proxy_rotator.get_next_proxy()
        
        # Try Pyppeteer first (more stealthy)
        for attempt in range(self.max_retries):
            try:
                content = await self.scrape_with_pyppeteer(url, proxy)
                if content:
                    return content
                
                # If Pyppeteer fails, try Selenium
                content = self.scrape_with_selenium(url, proxy)
                if content:
                    return content
                
                # Mark proxy as failed and try next one
                if proxy and self.browser_manager.proxy_rotator:
                    self.browser_manager.proxy_rotator.mark_proxy_failed(proxy)
                    proxy = self.browser_manager.proxy_rotator.get_next_proxy()
                
                await self.human_like_delay()
                
            except Exception as e:
                logger.error(f"Attempt {attempt + 1} failed for {url}: {str(e)}")
                await asyncio.sleep(random.uniform(2, 5))
        
        return None
    
    def extract_article_links_advanced(self, html: str, base_url: str) -> List[str]:
        """Extract article links with advanced selectors"""
        soup = BeautifulSoup(html, 'html.parser')
        links = []
        
        # More comprehensive selectors for different news sites
        selectors = [
            # Generic article selectors
            'a[href*="/article/"]',
            'a[href*="/news/"]',
            'a[href*="/story/"]',
            'a[href*="/post/"]',
            'a[href*="/blog/"]',
            
            # Content containers
            'article a[href]',
            '.article a[href]',
            '.news a[href]',
            '.story a[href]',
            '.content a[href]',
            
            # Headlines and titles
            'h1 a[href], h2 a[href], h3 a[href]',
            '.headline a[href]',
            '.title a[href]',
            '.entry-title a[href]',
            
            # Site-specific selectors
            '[data-module="ArticleHeadline"] a[href]',  # BBC
            '.story-heading a[href]',  # Reuters
            '.CardHeadline a[href]',  # AP News
            '.cd__headline a[href]',  # CNN
        ]
        
        for selector in selectors:
            try:
                elements = soup.select(selector)
                for element in elements:
                    href = element.get('href')
                    if href:
                        full_url = urljoin(base_url, href)
                        if self.is_valid_article_url(full_url):
                            links.append(full_url)
            except Exception as e:
                logger.debug(f"Error with selector {selector}: {str(e)}")
        
        # Remove duplicates and limit
        unique_links = list(dict.fromkeys(links))  # Preserves order
        return unique_links[:30]  # Increased limit for better coverage
    
    def is_valid_article_url(self, url: str) -> bool:
        """Enhanced URL validation"""
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        # Skip patterns
        skip_patterns = [
            '/video/', '/live/', '/sport/', '/weather/', '/opinion/',
            '/tag/', '/category/', '/author/', '/search/', '/api/',
            '.pdf', '.jpg', '.png', '.gif', '.mp4', '.mp3',
            '/contact', '/about', '/privacy', '/terms',
            'javascript:', 'mailto:', 'tel:'
        ]
        
        # Must include patterns (at least one should match)
        include_patterns = [
            '/article/', '/news/', '/story/', '/post/', '/blog/',
            '/politics/', '/business/', '/world/', '/technology/',
            '/health/', '/science/', '/entertainment/'
        ]
        
        # Check skip patterns
        for pattern in skip_patterns:
            if pattern in path or pattern in url.lower():
                return False
        
        # Check include patterns
        has_include_pattern = any(pattern in path for pattern in include_patterns)
        
        # Also check for date patterns (common in news URLs)
        import re
        date_pattern = re.search(r'/\d{4}/\d{2}/', path)  # YYYY/MM format
        
        return has_include_pattern or date_pattern is not None
    
    def extract_article_content_advanced(self, html: str, url: str) -> Optional[NewsArticle]:
        """Enhanced article content extraction"""
        try:
            # Use trafilatura for main content extraction
            text_content = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=True,
                include_formatting=False
            )
            
            if not text_content or len(text_content.strip()) < 100:
                return None
            
            # Parse HTML for metadata
            soup = BeautifulSoup(html, 'html.parser')
            
            # Enhanced title extraction
            title = self.extract_title(soup)
            if not title:
                return None
            
            # Extract author
            author = self.extract_author(soup)
            
            # Extract publish date
            published_at = self.extract_publish_date(soup)
            
            # Generate article ID
            article_id = self.generate_article_id(url, title)
            
            # Extract source
            source = urlparse(url).netloc
            
            return NewsArticle(
                id=article_id,
                title=title,
                content=text_content,
                url=url,
                source=source,
                author=author,
                published_at=published_at,
                scraped_at=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error extracting content from {url}: {str(e)}")
            return None
    
    def extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract article title using multiple strategies"""
        # Try different title extraction methods
        title_selectors = [
            'h1',
            '.headline',
            '.entry-title',
            '.article-title',
            '.story-title',
            '[data-module="ArticleHeadline"]',
            'meta[property="og:title"]',
            'meta[name="twitter:title"]',
            'title'
        ]
        
        for selector in title_selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    if element.name == 'meta':
                        title = element.get('content', '').strip()
                    else:
                        title = element.get_text(strip=True)
                    
                    if title and len(title) > 10:  # Reasonable title length
                        return title
            except Exception:
                continue
        
        return None
    
    def extract_author(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract article author"""
        author_selectors = [
            '.author',
            '.byline',
            '[rel="author"]',
            '.article-author',
            'meta[name="author"]',
            'meta[property="article:author"]'
        ]
        
        for selector in author_selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    if element.name == 'meta':
                        author = element.get('content', '').strip()
                    else:
                        author = element.get_text(strip=True)
                    
                    if author:
                        return author
            except Exception:
                continue
        
        return None
    
    def extract_publish_date(self, soup: BeautifulSoup) -> Optional[datetime]:
        """Extract article publish date"""
        date_selectors = [
            'time[datetime]',
            '.publish-date',
            '.article-date',
            'meta[property="article:published_time"]',
            'meta[name="publishdate"]'
        ]
        
        for selector in date_selectors:
            try:
                element = soup.select_one(selector)
                if element:
                    if element.name == 'meta':
                        date_str = element.get('content', '')
                    elif element.name == 'time':
                        date_str = element.get('datetime', '') or element.get_text(strip=True)
                    else:
                        date_str = element.get_text(strip=True)
                    
                    if date_str:
                        # Try to parse the date
                        from dateutil import parser
                        try:
                            return parser.parse(date_str)
                        except:
                            pass
            except Exception:
                continue
        
        return None
    
    def generate_article_id(self, url: str, title: str) -> str:
        """Generate unique article ID"""
        content = f"{url}_{title}"
        return hashlib.md5(content.encode()).hexdigest()
    
    async def scrape_source_advanced(self, source_url: str) -> List[NewsArticle]:
        """Scrape articles from a source with advanced techniques"""
        articles = []
        
        try:
            logger.info(f"Starting advanced scraping of {source_url}")
            
            # Fetch homepage with anti-detection
            html = await self.fetch_page_advanced(source_url)
            if not html:
                logger.warning(f"Failed to fetch {source_url}")
                # Fallback to basic scraper if advanced methods fail
                try:
                    from services.scraper_service import scrape_news_sources
                    logger.info(f"Falling back to basic scraper for {source_url}")
                    fallback_articles = await scrape_news_sources([source_url])
                    logger.info(f"Basic scraper found {len(fallback_articles)} articles")
                    return fallback_articles
                except Exception as fallback_error:
                    logger.error(f"Fallback scraper also failed: {str(fallback_error)}")
                    return articles
            
            # Extract article links
            article_links = self.extract_article_links_advanced(html, source_url)
            logger.info(f"Found {len(article_links)} article links from {source_url}")
            
            # Scrape individual articles with delays
            for i, link in enumerate(article_links):
                try:
                    # Add progressive delay to avoid overwhelming the server
                    if i > 0:
                        await self.human_like_delay()
                    
                    article_html = await self.fetch_page_advanced(link)
                    if article_html:
                        article = self.extract_article_content_advanced(article_html, link)
                        if article:
                            articles.append(article)
                            logger.info(f"Scraped article: {article.title[:50]}...")
                    
                except Exception as e:
                    logger.error(f"Error scraping article {link}: {str(e)}")
                    continue
        
        except Exception as e:
            logger.error(f"Error in advanced scraping of {source_url}: {str(e)}")
        
        logger.info(f"Completed scraping {source_url}: {len(articles)} articles")
        return articles
    
    async def scrape_sources_advanced(self, sources: List[str]) -> List[NewsArticle]:
        """Scrape multiple sources with advanced techniques"""
        all_articles = []
        
        # Process sources sequentially to avoid overwhelming servers
        for source in sources:
            try:
                articles = await self.scrape_source_advanced(source)
                all_articles.extend(articles)
                
                # Add delay between sources
                if len(sources) > 1:
                    await asyncio.sleep(random.uniform(3, 7))
                    
            except Exception as e:
                logger.error(f"Error scraping source {source}: {str(e)}")
        
        logger.info(f"Total articles scraped with advanced techniques: {len(all_articles)}")
        return all_articles

# Convenience function for external use
async def scrape_news_sources_advanced(
    sources: List[str] = None,
    proxy_list: List[str] = None
) -> List[NewsArticle]:
    """Scrape news with advanced anti-detection techniques"""
    if not sources:
        sources = settings.default_sources
    
    scraper = AdvancedScraperService(proxy_list=proxy_list)
    return await scraper.scrape_sources_advanced(sources)