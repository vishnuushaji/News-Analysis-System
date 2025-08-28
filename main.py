"""
FastAPI News Analysis System
Main application entry point
"""
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from api.routes import router
from services.enhanced_task_queue import start_enhanced_task_queue
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="News Analysis System",
    description="A Python news analysis system that scrapes content, analyzes with LLMs, and assigns risk scores",
    version="1.0.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include API routes
app.include_router(router, prefix="/api")

@app.get("/")
async def root():
    """Serve the main page"""
    return FileResponse("static/index.html")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "news-analysis-system"}

# Startup event to initialize enhanced services
@app.on_event("startup")
async def startup_event():
    """Initialize enhanced task queue on startup"""
    try:
        start_enhanced_task_queue()
        logger.info("Enhanced task queue started successfully")
    except Exception as e:
        logger.error(f"Error starting enhanced task queue: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=5000,
        reload=True,
        log_level="info"
    )
