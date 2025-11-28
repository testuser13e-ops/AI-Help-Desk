"""
Sentiment analysis service
"""
from typing import Dict
import re


class SentimentService:
    """Service for analyzing sentiment in user messages"""
    
    # Positive sentiment indicators
    POSITIVE_PATTERNS = [
        r'\b(thanks|thank you|appreciate|great|excellent|perfect|awesome|helpful|solved|fixed|worked)\b',
        r'\b(all good|all set|that\'s it|perfect|great|wonderful)\b',
        r'\b(👍|✅|😊|😄|🙏)',
    ]
    
    # Negative sentiment indicators
    NEGATIVE_PATTERNS = [
        r'\b(frustrated|angry|annoyed|upset|disappointed|terrible|awful|horrible|useless|broken|stupid)\b',
        r'\b(not working|doesn\'t work|still broken|still not working|waste of time)\b',
        r'\b(😠|😡|😤|😞|😢|😭|💔)',
    ]
    
    # Neutral/uncertain indicators
    NEUTRAL_PATTERNS = [
        r'\b(maybe|perhaps|possibly|not sure|uncertain|confused)\b',
        r'\b(how|what|why|when|where|can you|could you)\b',
    ]
    
    def __init__(self):
        pass
    
    def analyze_sentiment(self, message: str) -> Dict:
        """
        Analyze sentiment of a message
        
        Returns dict with:
        - sentiment: 'positive', 'negative', or 'neutral'
        - score: float between -1.0 (very negative) and 1.0 (very positive)
        """
        message_lower = message.lower()
        
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        
        # Count positive matches
        for pattern in self.POSITIVE_PATTERNS:
            matches = len(re.findall(pattern, message_lower, re.IGNORECASE))
            positive_count += matches
        
        # Count negative matches
        for pattern in self.NEGATIVE_PATTERNS:
            matches = len(re.findall(pattern, message_lower, re.IGNORECASE))
            negative_count += matches
        
        # Count neutral matches
        for pattern in self.NEUTRAL_PATTERNS:
            matches = len(re.findall(pattern, message_lower, re.IGNORECASE))
            neutral_count += matches
        
        # Calculate score
        total_signals = positive_count + negative_count + neutral_count
        
        if total_signals == 0:
            # No clear sentiment signals - default to neutral
            return {
                "sentiment": "neutral",
                "score": 0.0
            }
        
        # Weighted score: positive signals add, negative subtract
        score = (positive_count - negative_count) / max(total_signals, 1)
        
        # Normalize to -1.0 to 1.0 range
        score = max(-1.0, min(1.0, score))
        
        # Determine sentiment category
        if score > 0.3:
            sentiment = "positive"
        elif score < -0.3:
            sentiment = "negative"
        else:
            sentiment = "neutral"
        
        return {
            "sentiment": sentiment,
            "score": round(score, 2)
        }

