"""
Claim Extraction Service
Deconstructs claims into structured entities using LLM
"""
import json
import re
import logging
from typing import Dict, Any, Optional, List
import google.generativeai as genai
from app.core.config import settings

logger = logging.getLogger(__name__)


class ClaimExtractor:
    """Extracts structured information from claims"""
    
    def __init__(self):
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
            logger.info("Claim extractor initialized with Gemini model")
        else:
            self.model = None
            logger.warning("Claim extractor initialized without Gemini API key - using rule-based extraction")
    
    async def extract(self, claim_text: str) -> Dict[str, Any]:
        """
        Extract structured claim information
        
        Returns:
            dict: {
                "entities": List[str],
                "claim_type": str,
                "urgency_level": str,
                "extracted_claim": str,
                "time_reference": Optional[str]
            }
        """
        if not self.model:
            # Fallback to rule-based extraction
            return self._rule_based_extraction(claim_text)
        
        prompt = self._build_extraction_prompt(claim_text)
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": settings.GEMINI_TEMPERATURE,
                    "max_output_tokens": settings.GEMINI_MAX_TOKENS,
                }
            )
            
            result = self._parse_llm_response(response.text)
            result["extracted_claim"] = claim_text
            logger.info(f"Successfully extracted claim info for: {claim_text[:50]}...")
            return result
            
        except Exception as e:
            logger.error(f"Error extracting claim with LLM: {str(e)}")
            # Fallback on error
            return self._rule_based_extraction(claim_text)
    
    def _build_extraction_prompt(self, claim_text: str) -> str:
        """Build prompt for claim extraction"""
        return f"""You are an expert at analyzing news claims and extracting structured information.

Analyze the following claim and extract:
1. **Entities**: Key people, organizations, subjects, and objects mentioned
2. **Claim Type**: The category of claim (e.g., medical breakthrough, political statement, scientific discovery, rumor, etc.)
3. **Urgency Level**: How urgent is this claim (high/medium/low)
4. **Time Reference**: Any temporal information mentioned (dates, "recent", "today", etc.)

Claim: "{claim_text}"

Respond ONLY with valid JSON in this exact format:
{{
    "entities": ["entity1", "entity2"],
    "claim_type": "type",
    "urgency_level": "high|medium|low",
    "time_reference": "optional time info"
}}

Do not include any explanation or additional text."""
    
    def _parse_llm_response(self, response_text: str) -> Dict[str, Any]:
        """Parse LLM response to extract JSON"""
        # Try to find JSON in response
        json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
        
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse LLM JSON response: {e}")
        
        # Fallback
        return self._rule_based_extraction(response_text)
    
    def _rule_based_extraction(self, text: str) -> Dict[str, Any]:
        """Fallback rule-based extraction"""
        # Extract potential entities (capitalized words)
        entities = []
        
        # Common patterns for entity extraction
        patterns = [
            r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b',  # Capitalized words
            r'\b(scientists|researchers|experts|officials|government)\b',
            r'\b(AI|COVID|cancer|climate|economy|election)\b',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            entities.extend(matches)
        
        # Deduplicate
        entities = list(set(entities))[:10]
        
        # Determine claim type
        claim_type = "general"
        text_lower = text.lower()
        
        if any(word in text_lower for word in ["cure", "treatment", "health", "disease", "medical"]):
            claim_type = "medical"
        elif any(word in text_lower for word in ["election", "vote", "politician", "government", "law"]):
            claim_type = "political"
        elif any(word in text_lower for word in ["study", "research", "scientist", "discovery"]):
            claim_type = "scientific"
        elif any(word in text_lower for word in ["rumor", "fake", "hoax", "false"]):
            claim_type = "rumor"
        
        # Determine urgency
        urgency_level = "medium"
        if any(word in text_lower for word in ["urgent", "breaking", "emergency", "alert"]):
            urgency_level = "high"
        elif any(word in text_lower for word in ["old", "past", "years ago"]):
            urgency_level = "low"
        
        # Extract time reference
        time_ref = None
        time_patterns = [
            r'\b(\d{4})\b',  # Year
            r'\b(january|february|march|april|may|june|july|august|september|october|november|december)\b',
            r'\b(today|yesterday|recent|latest|new)\b',
            r'\b(\d+\s+(days?|weeks?|months?|years?)\s+ago)\b',
        ]
        
        for pattern in time_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                time_ref = match.group()
                break
        
        return {
            "entities": entities,
            "claim_type": claim_type,
            "urgency_level": urgency_level,
            "time_reference": time_ref,
            "extracted_claim": text
        }


# Singleton instance
claim_extractor = ClaimExtractor()
