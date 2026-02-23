"""
Credibility Scoring Service
Scores source credibility based on trust map and other factors
"""
import re
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from app.core.config import settings


class CredibilityScorer:
    """Scores source credibility"""
    
    def __init__(self):
        self.trust_map = settings.TRUST_MAP
    
    def score(self, domain: str, publish_date: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Score credibility of a source
        
        Args:
            domain: Source domain
            publish_date: Publication date
            
        Returns:
            dict: {
                "credibility_score": int (1-10),
                "factors": list,
                "domain_type": str
            }
        """
        domain_lower = domain.lower()
        
        # Base credibility from trust map
        base_score = self._get_base_score(domain_lower)
        
        # Recency factor
        recency_score = self._get_recency_score(publish_date)
        
        # Calculate final score
        final_score = min(base_score + recency_score, 10)
        
        # Determine domain type
        domain_type = self._get_domain_type(domain_lower)
        
        factors = []
        if base_score >= 7:
            factors.append("Trusted source")
        if recency_score > 0:
            factors.append("Recent publication")
        elif recency_score < 0:
            factors.append("Outdated source")
        
        return {
            "credibility_score": final_score,
            "factors": factors,
            "domain_type": domain_type,
            "base_score": base_score,
            "recency_modifier": recency_score
        }
    
    def _get_base_score(self, domain: str) -> int:
        """Get base credibility score from trust map"""
        # Direct match
        if domain in self.trust_map:
            return self.trust_map[domain]
        
        # Check for partial matches
        for trusted_domain, score in self.trust_map.items():
            if trusted_domain in domain or domain in trusted_domain:
                return score
        
        # Check domain extension
        if ".gov" in domain:
            return 10
        if ".edu" in domain:
            return 8
        
        # Check for known news agencies
        news_agencies = ["reuters", "apnews", "bbc", "npr", "pbs", "nyt", "wapo"]
        if any(agency in domain for agency in news_agencies):
            return 7
        
        # Check for fact-check sites
        fact_check = ["snopes", "politifact", "factcheck", "facta"]
        if any(fc in domain for fc in fact_check):
            return 9
        
        # Default unknown
        return 3
    
    def _get_recency_score(self, publish_date: Optional[datetime]) -> int:
        """Get recency modifier"""
        if not publish_date:
            return 0
        
        now = datetime.utcnow()
        age = now - publish_date
        
        # Recent (within 7 days) - positive
        if age < timedelta(days=7):
            return 1
        # Within 30 days - neutral
        elif age < timedelta(days=30):
            return 0
        # Within 6 months - slight negative
        elif age < timedelta(days=180):
            return -1
        # Within 1 year - negative
        elif age < timedelta(days=365):
            return -2
        # Over 1 year - very negative
        else:
            return -3
    
    def _get_domain_type(self, domain: str) -> str:
        """Determine domain type"""
        if ".gov" in domain:
            return "Government"
        if ".edu" in domain:
            return "Educational"
        
        news_agencies = ["reuters", "apnews", "bbc", "npr", "cnn", "msnbc", "foxnews"]
        if any(agency in domain for agency in news_agencies):
            return "Major News"
        
        fact_check = ["snopes", "politifact", "factcheck", "facta"]
        if any(fc in domain for fc in fact_check):
            return "Fact Check"
        
        if "blog" in domain or "wordpress" in domain or "blogspot" in domain:
            return "Blog"
        
        if any(soc in domain for soc in ["twitter", "facebook", "instagram", "tiktok", "youtube"]):
            return "Social Media"
        
        return "General News"


# Singleton instance
credibility_scorer = CredibilityScorer()
