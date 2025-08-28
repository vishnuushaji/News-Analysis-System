"""
LLM service for content analysis and risk scoring
"""
import json
import os
from typing import Dict, List, Optional
from google import genai
from google.genai import types
import logging
from models.news_models import NewsArticle, LLMAnalysis, RiskLevel
from config import settings, get_prompt_template, get_risk_level

logger = logging.getLogger(__name__)

class LLMService:
    """LLM service for news analysis"""
    
    def __init__(self):
        # Note that the newest Gemini model series is "gemini-2.5-flash" or gemini-2.5-pro"
        # do not change this unless explicitly requested by the user
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY", ""))
        self.model = settings.llm_model
    
    def _get_risk_analysis_prompt(self, article: NewsArticle) -> str:
        """Generate risk analysis prompt"""
        template = get_prompt_template("risk_analysis_prompt")
        if not template:
            template = """
Analyze the following news article and provide a comprehensive risk assessment.

Consider these factors:
1. Market impact potential
2. Geopolitical implications
3. Economic consequences
4. Social stability effects
5. Regulatory changes
6. Public safety concerns

Article Title: {title}
Article Content: {content}
Source: {source}

Provide your analysis in JSON format with:
- sentiment_score (0-1, where 0 is very negative, 1 is very positive)
- sentiment_label (positive/negative/neutral)
- risk_score (0-1, where 0 is no risk, 1 is maximum risk)
- confidence (0-1, confidence in the assessment)
- key_topics (list of main topics/themes)
- summary (brief summary of the article)
- reasoning (explanation of the risk assessment)
"""
        
        return template.format(
            title=article.title,
            content=article.content[:3000],  # Limit content length
            source=article.source
        )
    
    def _get_sentiment_analysis_prompt(self, article: NewsArticle) -> str:
        """Generate sentiment analysis prompt"""
        template = get_prompt_template("sentiment_analysis_prompt")
        if not template:
            template = """
Analyze the sentiment of the following news article.

Article Title: {title}
Article Content: {content}

Provide your analysis in JSON format with:
- sentiment_score (0-1, where 0 is very negative, 1 is very positive)
- sentiment_label (positive/negative/neutral)
- confidence (0-1, confidence in the assessment)
- key_emotions (list of emotions detected)
"""
        
        return template.format(
            title=article.title,
            content=article.content[:2000]
        )
    
    async def analyze_article(self, article: NewsArticle) -> Optional[LLMAnalysis]:
        """Analyze a news article using LLM"""
        try:
            prompt = self._get_risk_analysis_prompt(article)
            
            system_prompt = "You are an expert news analyst specializing in risk assessment and sentiment analysis. Provide accurate, objective analysis based on the content. " + prompt
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=[
                    types.Content(role="user", parts=[types.Part(text=system_prompt)])
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=settings.temperature,
                    max_output_tokens=settings.max_tokens
                )
            )
            
            # Parse response
            raw_json = response.text
            if not raw_json:
                raise ValueError("Empty response from model")
            result = json.loads(raw_json)
            
            # Validate and normalize scores
            sentiment_score = max(0, min(1, float(result.get("sentiment_score", 0.5))))
            risk_score = max(0, min(1, float(result.get("risk_score", 0.5))))
            confidence = max(0, min(1, float(result.get("confidence", 0.5))))
            
            # Determine sentiment label
            sentiment_label = result.get("sentiment_label", "neutral")
            if sentiment_label not in ["positive", "negative", "neutral"]:
                if sentiment_score > 0.6:
                    sentiment_label = "positive"
                elif sentiment_score < 0.4:
                    sentiment_label = "negative"
                else:
                    sentiment_label = "neutral"
            
            # Determine risk level
            risk_level = get_risk_level(risk_score)
            
            return LLMAnalysis(
                sentiment_score=sentiment_score,
                sentiment_label=sentiment_label,
                risk_score=risk_score,
                risk_level=RiskLevel(risk_level),
                confidence=confidence,
                key_topics=result.get("key_topics", []),
                summary=result.get("summary", ""),
                reasoning=result.get("reasoning", "")
            )
            
        except Exception as e:
            logger.error(f"Error analyzing article {article.id}: {str(e)}")
            return None
    
    async def batch_analyze_articles(self, articles: List[NewsArticle]) -> Dict[str, LLMAnalysis]:
        """Analyze multiple articles"""
        results = {}
        
        for article in articles:
            try:
                analysis = await self.analyze_article(article)
                if analysis:
                    results[article.id] = analysis
                    logger.info(f"Analyzed article: {article.title[:50]}... (Risk: {analysis.risk_level})")
            except Exception as e:
                logger.error(f"Failed to analyze article {article.id}: {str(e)}")
        
        return results
    
    def update_model_config(self, model: str = None, temperature: float = None, max_tokens: int = None):
        """Update LLM configuration"""
        if model:
            self.model = model
        if temperature is not None:
            settings.temperature = temperature
        if max_tokens:
            settings.max_tokens = max_tokens

# Global LLM service instance
llm_service = LLMService()
