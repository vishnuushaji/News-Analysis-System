#!/bin/bash

# News Analysis System - Setup Script

set -e

echo "🔧 News Analysis System Setup"
echo "=============================="

# Create project directories
echo "📁 Creating project directories..."
mkdir -p data logs static/css static/js

# Copy environment file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating environment file..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your Google API key"
fi

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

# Install system dependencies (Ubuntu/Debian)
if command -v apt-get &> /dev/null; then
    echo "🔧 Installing system dependencies..."
    sudo apt-get update
    sudo apt-get install -y chromium-browser curl
fi

# Install system dependencies (macOS)
if command -v brew &> /dev/null; then
    echo "🔧 Installing system dependencies..."
    brew install chromium curl
fi

# Make scripts executable
chmod +x scripts/*.sh

echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file and add your Google API key"
echo "2. Run: ./scripts/deploy.sh local"
echo "3. Open http://localhost:5000 in your browser"