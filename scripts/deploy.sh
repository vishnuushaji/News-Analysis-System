#!/bin/bash

# News Analysis System - Deployment Script

set -e

echo "🚀 News Analysis System Deployment Script"
echo "========================================="

# Check if environment file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found"
    echo "Please copy .env.example to .env and configure your settings"
    exit 1
fi

# Check if Google API key is set
if grep -q "your_google_ai_api_key_here" .env; then
    echo "❌ Error: Please configure your GOOGLE_API_KEY in .env file"
    exit 1
fi

echo "✅ Environment configuration found"

# Check deployment method
if [ "$1" = "vercel" ]; then
    echo "🌐 Deploying to Vercel..."
    
    # Check if Vercel CLI is installed
    if ! command -v vercel &> /dev/null; then
        echo "Installing Vercel CLI..."
        npm install -g vercel
    fi
    
    # Deploy to Vercel
    vercel --prod
    
    echo "✅ Deployed to Vercel successfully!"
    echo "Don't forget to set environment variables in Vercel dashboard"

elif [ "$1" = "docker" ]; then
    echo "🐳 Building and running with Docker..."
    
    # Build Docker image
    docker build -t news-analysis-system .
    
    # Run with Docker Compose
    docker-compose up -d
    
    echo "✅ Docker deployment complete!"
    echo "Application running at http://localhost:8000"

elif [ "$1" = "local" ]; then
    echo "💻 Starting local development server..."
    
    # Install dependencies
    pip install -r requirements.txt
    
    # Create data directory
    mkdir -p data
    
    # Start the application
    python main.py
    
else
    echo "Usage: $0 [vercel|docker|local]"
    echo ""
    echo "Deployment options:"
    echo "  vercel  - Deploy to Vercel (serverless)"
    echo "  docker  - Deploy with Docker Compose"
    echo "  local   - Run locally"
    exit 1
fi