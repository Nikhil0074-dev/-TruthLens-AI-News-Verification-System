"""
Sentiment & Emotional Language Detection Service
Detects emotional intensity and bias in evidence
"""
import re
from typing import Dict, Any, List
from textblob import TextBlob


class SentimentAnalyzer:
    """Analyzes sentiment and emotional language"""
    
    def __init__(self):
        # Emotional language patterns
        self.emotional_patterns = {
            "fear": [
                r"\b(danger|threat|warning|scary|terrifying|horror|deadly|fatal|killer|disease|plague|epidemic|pandemic)\b"
            ],
            "anger": [
                r"\b(outrage|angry|furious|scandal|corrupt|evil|terrible|horrible|disgusting|hate)\b"
            ],
            "excitement": [
                r"\b(breakthrough|revolutionary|amazing|incredible|miracle|shocking|unbelievable|stunning)\b"
            ],
            "urgency": [
                r"\b(urgent|immediately|now|breaking|alert|emergency|critical|act now|limited|time)\b"
            ]
        }
        
        # Clickbait patterns
        self.clickbait_patterns = [
            r"\b(you won't believe|what happened next|shocking|miracle|cure|secret)\b",
            r"\?{2,}",
            r"!{3,}",
            r"^ALL CAPS",
            r"\b(click|share|like|subscribe)\b",
        ]
    
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment and emotional content
        
        Args:
            text: Text to analyze
            
        Returns:
            dict: {
                "sentiment": float (-1 to 1),
                "emotional_intensity": float (0 to 1),
                "emotions": dict,
                "is_clickbait": bool,
                "bias_indicators": list
            }
        """
        # Get basic sentiment
        blob = TextBlob(text)
        sentiment = blob.sentiment.polarity
        subjectivity = blob.sentiment.subjectivity
        
        # Detect emotions
        emotions = self._detect_emotions(text)
        
        # Calculate emotional intensity
        emotional_intensity = self._calculate_intensity(emotions, text)
        
        # Detect clickbait
        is_clickbait = self._detect_clickbait(text)
        
        # Detect bias indicators
        bias_indicators = self._detect_bias(text)
        
        return {
            "sentiment": sentiment,
            "subjectivity": subjectivity,
            "emotional_intensity": emotional_intensity,
            "emotions": emotions,
            "is_clickbait": is_clickbait,
            "bias_indicators": bias_indicators
        }
    
    def _detect_emotions(self, text: str) -> Dict[str, float]:
        """Detect emotional content"""
        text_lower = text.lower()
        emotions = {}
        
        for emotion, patterns in self.emotional_patterns.items():
            count = 0
            for pattern in patterns:
                matches = re.findall(pattern, text_lower)
                count += len(matches)
            
            # Normalize to 0-1
            emotions[emotion] = min(count / 5, 1.0)
        
        return emotions
    
    def _calculate_intensity(self, emotions: Dict[str, float], text: str) -> float:
        """Calculate overall emotional intensity"""
        # Check for ALL CAPS words
        caps_words = re.findall(r'\b[A-Z]{3,}\b', text)
        caps_intensity = min(len(caps_words) / 10, 1.0)
        
        # Check for exclamation marks
        exclaim_count = text.count('!')
        exclaim_intensity = min(exclaim_count / 5, 1.0)
        
        # Combine with emotion scores
        emotion_max = max(emotions.values()) if emotions else 0
        
        # Weighted average
        intensity = (emotion_max * 0.4) + (caps_intensity * 0.3) + (exclaim_intensity * 0.3)
        
        return min(intensity, 1.0)
    
    def _detect_clickbait(self, text: str) -> bool:
        """Detect if text is clickbait"""
        # Check patterns
        for pattern in self.clickbait_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        # Check title case ratio
        words = text.split()
        if words:
            title_case = sum(1 for w in words if w and w[0].isupper())
            if title_case / len(words) > 0.8:
                return True
        
        return False
    
    def _detect_bias_indicators(self, text: str) -> List[str]:
        """Detect potential bias indicators"""
        indicators = []
        text_lower = text.lower()
        
        # Loaded language
        loaded_words = [
            "clearly", "obviously", "everyone knows", "radical", "extreme",
            "liberal", "conservative", "propaganda", "fake news"
        ]
        
        for word in loaded_words:
            if word in text_lower:
                indicators.append(f"Loaded language: {word}")
        
        # Ad hominem
        if re.search(r'\b(stupid|idiot|moron|dumb|liar|fake)\b', text_lower):
            indicators.append("Ad hominem language")
        
        # Unsupported claims
        if re.search(r'\b(many people say|everyone knows|they say)\b', text_lower):
            indicators.append("Vague attribution")
        
        return indicators


# Singleton instance
sentiment_analyzer = SentimentAnalyzer()
