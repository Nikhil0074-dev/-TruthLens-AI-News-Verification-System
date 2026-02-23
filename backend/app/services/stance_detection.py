"""
Stance Detection Service
Determines if evidence supports, refutes, or is neutral to the claim
"""
import json
import re
from typing import Dict, Any, Optional
import google.generativeai as genai
from app.core.config import settings


class StanceDetector:
    """Detects stance of evidence relative to claim"""
    
    def __init__(self):
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        else:
            self.model = None
    
    async def detect(self, claim: str, evidence_text: str, evidence_title: str = "") -> Dict[str, Any]:
        """
        Detect stance of evidence
        
        Args:
            claim: The original claim
            evidence_text: Extracted evidence content
            evidence_title: Title of evidence source
            
        Returns:
            dict: {
                "stance": "supports|refutes|neutral",
                "confidence": float,
                "reasoning": str
            }
        """
        # Truncate evidence if too long
        evidence = evidence_text[:3000]
        
        if not self.model:
            return self._rule_based_detection(claim, evidence)
        
        prompt = self._build_stance_prompt(claim, evidence, evidence_title)
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": settings.GEMINI_TEMPERATURE,
                    "max_output_tokens": 512,
                }
            )
            
            result = self._parse_stance_response(response.text)
            return result
            
        except Exception:
            return self._rule_based_detection(claim, evidence)
    
    def _build_stance_prompt(self, claim: str, evidence: str, title: str) -> str:
        """Build prompt for stance detection"""
        title_context = f"Source: {title}" if title else ""
        
        return f"""Analyze the stance of the following evidence relative to the claim.

CLAIM: "{claim}"

EVIDENCE {title_context}:
"{evidence[:2000]}"

Determine if this evidence:
- **SUPPORTS**: The evidence confirms or agrees with the claim
- **REFUTES**: The evidence contradicts or disproves the claim
- **NEUTRAL**: The evidence neither supports nor refutes the claim

Respond ONLY with valid JSON:
{{
    "stance": "supports|refutes|neutral",
    "confidence": 0.0-1.0,
    "reasoning": "brief explanation"
}}

Do not include any explanation outside the JSON."""
    
    def _parse_stance_response(self, response_text: str) -> Dict[str, Any]:
        """Parse stance from LLM response"""
        # Try to find JSON
        json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
        
        if json_match:
            try:
                result = json.loads(json_match.group())
                
                # Validate stance
                if result.get("stance") not in ["supports", "refutes", "neutral"]:
                    raise ValueError("Invalid stance")
                
                return {
                    "stance": result.get("stance", "neutral"),
                    "confidence": float(result.get("confidence", 0.5)),
                    "reasoning": result.get("reasoning", "")
                }
            except (json.JSONDecodeError, ValueError):
                pass
        
        # Fallback
        return {
            "stance": "neutral",
            "confidence": 0.5,
            "reasoning": "Unable to determine stance"
        }
    
    def _rule_based_detection(self, claim: str, evidence: str) -> Dict[str, Any]:
        """Fallback rule-based stance detection"""
        claim_lower = claim.lower()
        evidence_lower = evidence.lower()
        
        # Check for supporting keywords
        supporting_keywords = [
            "confirms", "verified", "true", "correct", "accurate",
            "supported", "confirmed", "proven", "demonstrates",
            "evidence shows", "study confirms", "research shows"
        ]
        
        # Check for refuting keywords
        refuting_keywords = [
            "false", "fake", "hoax", "misleading", "untrue",
            "denied", "rejected", "debunked", "disproved", "incorrect",
            "not true", "no evidence", "unverified", "rumor"
        ]
        
        # Count occurrences
        supporting_count = sum(1 for kw in supporting_keywords if kw in evidence_lower)
        refuting_count = sum(1 for kw in refuting_keywords if kw in evidence_lower)
        
        # Check for claim negation (refutes pattern)
        negation_patterns = [
            r"not true", r"is false", r"no evidence", r"denied",
            r"debunked", r"misleading", r"not confirmed"
        ]
        
        for pattern in negation_patterns:
            if re.search(pattern, evidence_lower):
                refuting_count += 1
        
        # Determine stance
        if supporting_count > refuting_count:
            stance = "supports"
            confidence = min(0.5 + (supporting_count * 0.1), 0.9)
        elif refuting_count > supporting_count:
            stance = "refutes"
            confidence = min(0.5 + (refuting_count * 0.1), 0.9)
        else:
            stance = "neutral"
            confidence = 0.5
        
        return {
            "stance": stance,
            "confidence": confidence,
            "reasoning": "Rule-based analysis"
        }


# Singleton instance
stance_detector = StanceDetector()
