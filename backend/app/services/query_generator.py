"""
Search Query Generation Service
Generates optimized search queries for evidence gathering
"""
import json
import re
from typing import List, Dict, Any
import google.generativeai as genai
from app.core.config import settings


class QueryGenerator:
    """Generates optimized search queries from claims"""
    
    def __init__(self):
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self.model = genai.GenerativeModel(settings.GEMINI_MODEL)
        else:
            self.model = None
    
    async def generate(self, claim_text: str, extracted_data: Dict[str, Any]) -> List[str]:
        """
        Generate 3-5 optimized search queries
        
        Args:
            claim_text: Original claim text
            extracted_data: Data from claim extractor
            
        Returns:
            List of search queries
        """
        if not self.model:
            return self._rule_based_generation(claim_text, extracted_data)
        
        prompt = self._build_query_prompt(claim_text, extracted_data)
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": settings.GEMINI_TEMPERATURE,
                    "max_output_tokens": 512,
                }
            )
            
            queries = self._parse_queries(response.text)
            return queries
            
        except Exception:
            return self._rule_based_generation(claim_text, extracted_data)
    
    def _build_query_prompt(self, claim_text: str, extracted_data: Dict[str, Any]) -> str:
        """Build prompt for query generation"""
        entities = extracted_data.get("entities", [])
        claim_type = extracted_data.get("claim_type", "general")
        
        return f"""Generate 5 optimized search queries to verify the following claim.

Claim: "{claim_text}"

Claim Type: {claim_type}
Key Entities: {", ".join(entities[:5])}

The queries should:
1. Include key entities from the claim
2. Look for primary sources (Reuters, AP, BBC, etc.)
3. Include fact-check terms where appropriate
4. Be specific and targeted

Respond ONLY with a JSON array of strings (no explanation):
["query1", "query2", "query3", "query4", "query5"]"""
    
    def _parse_queries(self, response_text: str) -> List[str]:
        """Parse queries from LLM response"""
        # Try to find JSON array
        json_match = re.search(r'\[[^\]]*\]', response_text, re.DOTALL)
        
        if json_match:
            try:
                queries = json.loads(json_match.group())
                if isinstance(queries, list) and all(isinstance(q, str) for q in queries):
                    return queries[:5]
            except json.JSONDecodeError:
                pass
        
        # Fallback
        return []
    
    def _rule_based_generation(self, claim_text: str, extracted_data: Dict[str, Any]) -> List[str]:
        """Fallback rule-based query generation"""
        queries = []
        entities = extracted_data.get("entities", [])
        claim_type = extracted_data.get("claim_type", "general")
        
        # Base query
        base_query = claim_text
        
        # Generate variations
        if entities:
            # Entity-focused queries
            queries.append(f"{' '.join(entities[:3])} fact check")
            queries.append(f"{' '.join(entities[:2])} verified news")
            
            if claim_type == "medical":
                queries.append(f"{entities[0]} medical study verified")
            elif claim_type == "scientific":
                queries.append(f"{entities[0]} research peer reviewed")
            else:
                queries.append(f"{entities[0]} latest news")
        
        # Add general queries
        queries.append(f"{claim_text} Reuters")
        queries.append(f"{claim_text} fact check")
        
        return queries[:5]


# Singleton instance
query_generator = QueryGenerator()
