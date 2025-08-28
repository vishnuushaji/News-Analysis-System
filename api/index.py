"""
Vercel entry point for the News Analysis System
"""
import sys
import os

# Add the parent directory to Python path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app

# Export the app for Vercel
handler = app