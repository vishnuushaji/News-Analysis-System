# Overview

This is a comprehensive Python-based news analysis system that combines web scraping, AI-powered content analysis, and real-time risk assessment. The system scrapes news articles from multiple sources, analyzes them using Google's Gemini AI for sentiment and risk scoring, and provides a web interface for managing tasks and viewing results. It's designed with high availability in mind, featuring multiple storage backends and advanced scraping techniques.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Core Framework
- **FastAPI**: Modern REST API framework with automatic documentation
- **Python 3.11+**: Primary runtime environment
- **Async/Await**: Asynchronous processing throughout the application

## Web Scraping Strategy
The system implements a multi-tier scraping approach:
- **Basic Scraper**: Uses aiohttp and trafilatura for standard content extraction
- **Advanced Scraper**: Employs Selenium, undetected Chrome, and Pyppeteer for complex sites
- **Stealth Techniques**: Proxy rotation, user agent spoofing, and CAPTCHA handling
- **Content Extraction**: Multiple fallback strategies using BeautifulSoup and trafilatura

## AI Analysis Pipeline
- **Google Gemini Integration**: Uses gemini-2.5-flash model for content analysis
- **Multi-Factor Risk Assessment**: Evaluates market impact, geopolitical implications, economic consequences, social stability, and regulatory changes
- **Sentiment Analysis**: Provides scored sentiment analysis with confidence metrics
- **Template-Driven Prompts**: Configurable prompt templates for different analysis types

## Task Processing Architecture
- **Enhanced Task Queue**: Redis-backed queue system with MongoDB persistence
- **Priority-Based Processing**: Configurable task priorities (LOW, NORMAL, HIGH, URGENT)
- **Concurrent Workers**: Multiple worker processes for parallel task execution
- **Graceful Fallback**: Falls back to in-memory queue if Redis is unavailable

## Storage Strategy
Triple-tier storage architecture with automatic fallback:
1. **MongoDB**: Primary persistent storage for production
2. **Redis**: High-performance caching and queue management
3. **JSON Files**: Fallback storage when database services are unavailable

## Web Interface
- **Bootstrap 5**: Responsive dashboard for task management
- **Real-time Updates**: Dynamic status updates and result display
- **Static File Serving**: FastAPI serves the frontend directly

## Configuration Management
- **Environment Variables**: API keys and service configurations
- **Pydantic Settings**: Type-safe configuration management
- **Template System**: Customizable analysis prompts stored as text files

## Deployment Architecture
- **Vercel Integration**: Serverless deployment configuration with Python 3.11
- **Health Checks**: Built-in health monitoring endpoints
- **Logging**: Structured logging throughout the application

# External Dependencies

## AI Services
- **Google Gemini API**: Content analysis and risk assessment (requires GOOGLE_API_KEY)
- **Google AI Client Library**: Python SDK for Gemini integration

## Database Services
- **MongoDB**: Primary document storage (optional, graceful fallback)
- **Redis**: Caching and queue management (optional, graceful fallback)

## Web Scraping Libraries
- **aiohttp**: Asynchronous HTTP client for basic scraping
- **Selenium**: Browser automation for complex sites
- **Pyppeteer**: Headless Chrome automation
- **undetected-chromedriver**: Stealth browser automation
- **trafilatura**: Content extraction and cleaning
- **BeautifulSoup**: HTML parsing and manipulation
- **fake-useragent**: User agent rotation for stealth scraping

## Web Framework
- **FastAPI**: Modern Python web framework
- **uvicorn**: ASGI server for FastAPI applications
- **Pydantic**: Data validation and settings management

## Frontend Libraries
- **Bootstrap 5**: CSS framework for responsive design
- **Font Awesome**: Icon library for UI elements

## Utility Libraries
- **python-dotenv**: Environment variable management
- **pymongo**: MongoDB Python driver
- **redis-py**: Redis Python client