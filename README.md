# News Analysis System

A comprehensive Python-based news analysis system that scrapes news websites, analyzes content using Google's Gemini AI, and provides real-time risk assessment and sentiment analysis. Features advanced web scraping with anti-detection techniques, MongoDB/Redis integration, and a modern web interface.

## 🚀 Features

- **Advanced Web Scraping**: Multi-strategy scraping with proxy rotation, CAPTCHA handling, and stealth browser techniques
- **AI-Powered Analysis**: Google Gemini integration for content analysis and risk scoring
- **Real-time Processing**: Concurrent task queue with multiple workers for efficient processing
- **Risk Assessment**: Multi-factor risk analysis covering market impact, geopolitical implications, and more
- **Modern API**: FastAPI-based REST API with automatic documentation
- **Flexible Storage**: MongoDB and Redis support with graceful fallback to file-based storage
- **Web Interface**: Responsive Bootstrap-based dashboard for managing tasks and viewing results
- **High Availability**: Robust error handling and failover mechanisms

## 📋 Requirements

- Python 3.11+
- Google AI API Key (for Gemini analysis)
- Optional: MongoDB and Redis for production deployment

## 🛠️ Installation

### Local Development

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd news-analysis-system
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env and add your Google API key
   ```

4. **Install system dependencies (for advanced scraping)**
   ```bash
   # Ubuntu/Debian
   sudo apt-get update
   sudo apt-get install chromium-browser

   # macOS
   brew install chromium
   ```

5. **Run the application**
   ```bash
   python main.py
   ```

### Docker Deployment

1. **Build the Docker image**
   ```bash
   docker build -t news-analysis-system .
   ```

2. **Run with Docker Compose**
   ```bash
   docker-compose up -d
   ```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Required
GOOGLE_API_KEY=your_google_ai_api_key_here

# Optional - Database Configuration
MONGODB_URL=mongodb://localhost:27017
MONGODB_DATABASE=news_analysis
REDIS_URL=redis://localhost:6379

# Optional - Application Configuration
DEFAULT_SOURCES=https://www.bbc.com/news,https://www.reuters.com,https://apnews.com
SCRAPER_CONCURRENT_LIMIT=5
SCRAPER_REQUEST_TIMEOUT=30
LLM_MODEL=gemini-2.5-flash
RISK_THRESHOLD_HIGH=0.7
RISK_THRESHOLD_MEDIUM=0.4
```

### API Keys Setup

1. **Google AI API Key**:
   - Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Create a new API key
   - Add it to your `.env` file as `GOOGLE_API_KEY`

## 🚀 Usage

### Web Interface

1. Open your browser and navigate to `http://localhost:5000`
2. Use the dashboard to:
   - Trigger new scraping tasks
   - View analysis results with risk scores
   - Monitor task progress in real-time
   - Configure system settings

### API Endpoints

#### Scraping

**Start a scraping task**
```bash
curl -X POST "http://localhost:5000/api/scrape" \
  -H "Content-Type: application/json" \
  -d '{
    "sources": ["https://www.bbc.com/news"],
    "analyze": true
  }'
```

**Get task status**
```bash
curl "http://localhost:5000/api/tasks"
```

#### Analysis

**Get analysis results**
```bash
curl "http://localhost:5000/api/analysis?limit=10&min_risk=medium"
```

**Get analysis statistics**
```bash
curl "http://localhost:5000/api/analysis/stats"
```

#### Configuration

**Get current LLM configuration**
```bash
curl "http://localhost:5000/api/config/llm"
```

**Update LLM settings**
```bash
curl -X PUT "http://localhost:5000/api/config/llm" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gemini-2.5-pro",
    "temperature": 0.3
  }'
```

## 📊 API Documentation

### Scraping Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/scrape` | POST | Start a new scraping task |
| `/api/tasks` | GET | Get all tasks |
| `/api/tasks/{task_id}` | GET | Get specific task details |

### Analysis Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/analysis` | GET | Get analysis results with filtering |
| `/api/analysis/stats` | GET | Get analysis statistics |
| `/api/articles` | GET | Get scraped articles |
| `/api/articles/{article_id}` | GET | Get specific article |

### Configuration Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/config/llm` | GET | Get LLM configuration |
| `/api/config/llm` | PUT | Update LLM settings |
| `/api/config/scraper` | GET | Get scraper configuration |
| `/api/config/scraper` | PUT | Update scraper settings |

### Query Parameters

**Analysis filtering:**
- `limit` (int): Number of results (default: 10)
- `offset` (int): Results offset (default: 0)
- `min_risk` (str): Minimum risk level (low/medium/high/critical)
- `source` (str): Filter by news source
- `start_date` (str): Start date (YYYY-MM-DD)
- `end_date` (str): End date (YYYY-MM-DD)

## 🏗️ Architecture

### Core Components

1. **Advanced Scraper Service**: Multi-strategy web scraping with anti-detection
2. **LLM Service**: Google Gemini integration for content analysis
3. **Enhanced Task Queue**: Concurrent processing with Redis/in-memory fallback
4. **Storage Services**: MongoDB with file-based fallback
5. **API Layer**: FastAPI-based REST endpoints
6. **Web Interface**: Bootstrap-based dashboard

### Data Flow

```
News Sources → Advanced Scraper → Article Storage → LLM Analysis → Risk Assessment → Results Dashboard
```

### Scraping Strategies

1. **Stealth Browser**: Pyppeteer with anti-detection techniques
2. **Undetected Chrome**: Selenium with stealth capabilities
3. **HTTP Requests**: Fallback method with rotating user agents
4. **Content Extraction**: Trafilatura for clean text extraction

### Risk Assessment Framework

The system evaluates multiple risk factors:

- **Market Impact**: Economic implications and market volatility
- **Geopolitical Risk**: International relations and political stability
- **Social Stability**: Public sentiment and social cohesion
- **Regulatory Changes**: Policy and legal implications
- **Confidence Score**: Uncertainty quantification

## 🐳 Deployment

### Production Deployment

1. **Environment Setup**
   ```bash
   export GOOGLE_API_KEY=your_key_here
   export MONGODB_URL=your_mongodb_url
   export REDIS_URL=your_redis_url
   ```

2. **Install production dependencies**
   ```bash
   pip install gunicorn
   ```

3. **Run with Gunicorn**
   ```bash
   gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   ```

### Vercel Deployment

1. **Install Vercel CLI**
   ```bash
   npm install -g vercel
   ```

2. **Deploy**
   ```bash
   vercel
   ```

3. **Configure environment variables in Vercel dashboard**

### Docker Production

```bash
docker build -t news-analysis-system:prod .
docker run -d \
  --name news-analysis \
  -p 8000:8000 \
  -e GOOGLE_API_KEY=your_key \
  -e MONGODB_URL=your_mongodb_url \
  news-analysis-system:prod
```

## 🔧 Development

### Project Structure

```
news-analysis-system/
├── api/                    # API routes and endpoints
├── models/                 # Data models and schemas
├── services/              # Core business logic
│   ├── advanced_scraper_service.py
│   ├── llm_service.py
│   ├── enhanced_task_queue.py
│   └── ...
├── static/                # Web interface assets
├── config.py              # Configuration management
├── main.py               # Application entry point
└── requirements.txt      # Python dependencies
```

### Adding New Features

1. **New Scrapers**: Extend `AdvancedScraperService` or create custom scrapers
2. **Analysis Models**: Modify LLM prompts in `llm_service.py`
3. **API Endpoints**: Add routes in `api/routes.py`
4. **Data Models**: Define schemas in `models/`

### Testing

```bash
# Run basic functionality test
python -c "from services.scraper_service import scrape_news_sources; import asyncio; print(asyncio.run(scrape_news_sources(['https://www.bbc.com/news'])))"

# Test API endpoints
curl "http://localhost:5000/health"
```

## 📈 Performance

### Optimization Tips

1. **Concurrent Scraping**: Adjust `SCRAPER_CONCURRENT_LIMIT` based on your resources
2. **Database Indexing**: Create indexes on frequently queried fields in MongoDB
3. **Redis Caching**: Enable Redis for better task queue performance
4. **Resource Limits**: Monitor memory usage during large scraping operations

### Monitoring

- Check `/health` endpoint for system status
- Monitor task queue length via API
- Track analysis success rates in logs
- Monitor API response times

## 🛡️ Security

### Best Practices

1. **API Keys**: Never commit API keys to version control
2. **Rate Limiting**: Respect website rate limits and robots.txt
3. **Environment Variables**: Use secure environment variable management
4. **Access Control**: Implement authentication for production deployments

### Rate Limiting

The scraper implements respectful rate limiting:
- Configurable delays between requests
- Concurrent request limits
- Human-like browsing patterns
- Automatic retry with exponential backoff

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For issues and questions:
1. Check the [Issues](../../issues) page
2. Review the API documentation at `/docs` when running locally
3. Ensure all environment variables are properly configured

## 🔄 Changelog

### Latest Updates
- Enhanced web scraping with multiple fallback strategies
- Google Gemini AI integration for advanced analysis
- Real-time task processing with multi-worker support
- Comprehensive risk assessment framework
- Production-ready deployment configurations

---

Built with ❤️ using FastAPI, Google Gemini, and modern Python technologies.