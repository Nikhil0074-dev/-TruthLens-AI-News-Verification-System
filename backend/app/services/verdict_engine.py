"""
Verdict Engine Service
Generates final verdict using LLM reasoning with evidence
"""
import json
import re
from typing import Dict, Any, List
import google.generativeai as genai
from app.core.config import settings
from app.models.claim import VerdictLabel


class VerdictEngine:
    """Generates verdict from evidence analysis"""
    
    def __init__(self):
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        else:
            self.model = None
    
    async def generate_verdict(
        self,
        claim: str,
        evidence_list: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate final verdict from evidence
        
        Args:
            claim: Original claim text
            evidence_list: List of processed evidence
            
        Returns:
            dict: {
                "verdict": "true|false|misleading|unverified",
                "confidence": int,
                "reasoning": str,
                "supporting_sources": int,
                "refuting_sources": int,
                "neutral_sources": int
            }
        """
        if not evidence_list:
            return self._default_verdict()
        
        if not self.model:
            return self._rule_based_verdict(claim, evidence_list)
        
        # Count sources by stance
        supporting = sum(1 for e in evidence_list if e.get("stance") == "supports")
        refuting = sum(1 for e in evidence_list if e.get("stance") == "refutes")
        neutral = sum(1 for e in evidence_list if e.get("stance") == "neutral")
        
        # Build evidence summary
        evidence_summary = self._build_evidence_summary(evidence_list)
        
        prompt = self._build_verdict_prompt(claim, evidence_summary, supporting, refuting, neutral)
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": settings.GEMINI_TEMPERATURE,
                    "max_output_tokens": 1024,
                }
            )
            
            result = self._parse_verdict_response(response.text)
            result["supporting_sources"] = supporting
            result["refuting_sources"] = refuting
            result["neutral_sources"] = neutral
            
            return result
            
        except Exception:
            return self._rule_based_verdict(claim, evidence_list)
    
    def _build_evidence_summary(self, evidence_list: List[Dict[str, Any]]) -> str:
        """Build evidence summary for LLM"""
        summary_parts = []
        
        for i, evidence in enumerate(evidence_list[:10], 1):
            title = evidence.get("title", "Untitled")[:100]
            stance = evidence.get("stance", "neutral")
            credibility = evidence.get("credibility_score", 5)
            content = evidence.get("content", "")[:300]
            
            summary_parts.append(
                f"{i}. [{stance.upper()}] (Credibility: {credibility}/10)\n"
                f"   Title: {title}\n"
                f"   Summary: {content}..."
            )
        
        return "\n\n".join(summary_parts)
    
    def _build_verdict_prompt(
        self,
        claim: str,
        evidence_summary: str,
        supporting: int,
        refuting: int,
        neutral: int
    ) -> str:
        """Build prompt for verdict generation"""
        return f"""You are an expert fact-checker. Analyze the following claim and evidence to determine its veracity.

CLAIM: "{claim}"

EVIDENCE SUMMARY:
{evidence_summary}

Source counts:
- Supporting sources: {supporting}
- Refuting sources: {refuting}
- Neutral sources: {neutral}

Based on the evidence provided, determine:
1. Is the claim TRUE, FALSE, MISLEADING, or UNVERIFIED?
2. How confident are you (0-100%)?
3. Provide clear reasoning based ONLY on the evidence

VERDICT CRITERIA:
- TRUE: Multiple credible sources confirm the claim
- FALSE: Multiple credible sources contradict the claim
- MISLEADING: Claim is technically true but lacks important context or is exaggerated
- UNVERIFIED: Insufficient evidence to determine

Respond ONLY with valid JSON:
{{
    "verdict": "true|false|misleading|unverified",
    "confidence": 0-100,
    "reasoning": "clear explanation based on evidence"
}}

Do not include any explanation outside the JSON."""
    
    def _parse_verdict_response(self, response_text: str) -> Dict[str, Any]:
        """Parse verdict from LLM response"""
        # Try to find JSON
        json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
        
        if json_match:
            try:
                result = json.loads(json_match.group())
                
                # Validate verdict label
                verdict = result.get("verdict", "unverified")
                if verdict not in ["true", "false", "misleading", "unverified"]:
                    verdict = "unverified"
                
                confidence = int(result.get("confidence", 50))
                confidence = max(0, min(100, confidence))
                
                return {
                    "verdict": verdict,
                    "confidence": confidence,
                    "reasoning": result.get("reasoning", "Based on evidence analysis")
                }
            except (json.JSONDecodeError, ValueError):
                pass
        
        # Fallback
        return {
            "verdict": "unverified",
            "confidence": 50,
            "reasoning": "Unable to generate verdict"
        }
    
    def _rule_based_verdict(
        self,
        claim: str,
        evidence_list: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Fallback rule-based verdict generation"""
        supporting_weighted = 0
        refuting_weighted = 0
        neutral_weighted = 0
        
        # Count sources
        supporting_count = sum(1 for e in evidence_list if e.get("stance") == "supports")
        refuting_count = sum(1 for e in evidence_list if e.get("stance") == "refutes")
        neutral_count = sum(1 for e in evidence_list if e.get("stance") == "neutral")
        
        for evidence in evidence_list:
            stance = evidence.get("stance", "neutral")
            credibility = evidence.get("credibility_score", 5)
            
            if stance == "supports":
                supporting_weighted += credibility
            elif stance == "refutes":
                refuting_weighted += credibility
            else:
                neutral_weighted += credibility
        
        # Determine verdict based on weighted scores
        if supporting_weighted > refuting_weighted * 1.5 and supporting_weighted > neutral_weighted:
            verdict = "true"
            confidence = min(50 + (supporting_weighted * 2), 90)
        elif refuting_weighted > supporting_weighted * 1.5 and refuting_weighted > neutral_weighted:
            verdict = "false"
            confidence = min(50 + (refuting_weighted * 2), 90)
        elif abs(supporting_weighted - refuting_weighted) < 10:
            verdict = "misleading"
            confidence = 50
        else:
            verdict = "unverified"
            confidence = 40
        
        reasoning = f"Based on analysis of {len(evidence_list)} sources: {supporting_count} supporting, {refuting_count} refuting, {neutral_count} neutral."
        
        return {
            "verdict": verdict,
            "confidence": confidence,
            "reasoning": reasoning,
            "supporting_sources": supporting_count,
            "refuting_sources": refuting_count,
            "neutral_sources": neutral_count
        }
    
    def _default_verdict(self) -> Dict[str, Any]:
        """Return default verdict when no evidence"""
        return {
            "verdict": "unverified",
            "confidence": 0,
            "reasoning": "No evidence found to verify this claim",
            "supporting_sources": 0,
            "refuting_sources": 0,
            "neutral_sources": 0
        }


# Singleton instance
verdict_engine = VerdictEngine()
