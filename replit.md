# News Analysis System

## Overview

This is a comprehensive news analysis system built with FastAPI that scrapes news articles from various sources, analyzes them using LLMs (Large Language Models), and assigns risk scores. The system provides real-time news monitoring capabilities with sentiment analysis and risk assessment features. It uses a file-based storage approach with JSON files and includes a web interface for managing scraping tasks and viewing analysis results.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Framework
- **FastAPI**: Modern, fast web framework for building APIs with automatic documentation
- **Uvicorn**: ASGI server for running the FastAPI application
- **Async/Await Pattern**: Used throughout for handling concurrent operations like web scraping

### News Scraping System
- **Aiohttp**: Asynchronous HTTP client for concurrent web scraping
- **Trafilatura**: Content extraction library for parsing news articles
- **BeautifulSoup**: HTML parsing for extracting article links and metadata
- **Rate Limiting**: Configurable concurrent request limits and timeouts to respect website policies

### LLM Integration
- **OpenAI GPT-5**: Latest OpenAI model for content analysis and risk assessment
- **Structured Prompts**: Template-based prompting system for consistent analysis
- **Dual Analysis Types**: Separate prompts for sentiment analysis and comprehensive risk assessment

### Data Storage
- **File-Based Storage**: JSON files for persisting articles and analysis results
- **Local Data Directory**: Simple file system approach without external database dependencies
- **Data Models**: Pydantic models for type safety and validation

### Task Management
- **In-Memory Queue**: Simple task queue for managing scraping and analysis jobs
- **Background Processing**: Asynchronous task execution with status tracking
- **Task Status Monitoring**: Real-time updates on scraping and analysis progress

### Risk Assessment Framework
- **Multi-Factor Analysis**: Evaluates market impact, geopolitical implications, economic consequences, social stability, and regulatory changes
- **Configurable Thresholds**: Customizable risk level boundaries (low/medium/high/critical)
- **Confidence Scoring**: Uncertainty quantification for analysis results

### Configuration Management
- **Pydantic Settings**: Type-safe configuration with environment variable support
- **Default Sources**: Pre-configured news sources (Reuters, BBC, AP News, CNN)
- **Flexible LLM Config**: Runtime adjustable model parameters

### Web Interface
- **Bootstrap Frontend**: Responsive web interface for system interaction
- **Real-time Updates**: Dynamic status updates and result visualization
- **Static File Serving**: FastAPI static file mounting for frontend assets

## External Dependencies

### AI/ML Services
- **OpenAI API**: GPT-5 model for natural language processing and risk analysis
- **OpenAI Python Client**: Official SDK for API communication

### Web Technologies
- **News Websites**: Reuters, BBC, AP News, CNN as default scraping targets
- **HTTP/HTTPS**: Standard web protocols for content retrieval

### Python Libraries
- **FastAPI**: Web framework and API development
- **Pydantic**: Data validation and settings management
- **Aiohttp**: Asynchronous HTTP client operations
- **Trafilatura**: Article content extraction
- **BeautifulSoup4**: HTML parsing and manipulation
- **Uvicorn**: ASGI server implementation

### Frontend Dependencies
- **Bootstrap 5.3.0**: CSS framework via CDN
- **Font Awesome 6.4.0**: Icon library via CDN
- **Standard Web APIs**: Browser-based JavaScript functionality

### Development Tools
- **Python Logging**: Built-in logging framework for system monitoring
- **JSON**: Standard data serialization format
- **Environment Variables**: Configuration through .env files