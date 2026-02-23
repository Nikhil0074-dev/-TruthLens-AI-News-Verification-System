"""
Verification Pipeline Service
Orchestrates the complete verification workflow
"""
import asyncio
from typing import Dict, Any, List
from uuid import UUID
from datetime import datetime

from app.services.claim_extractor import claim_extractor
from app.services.query_generator import query_generator
from app.services.search_service import search_service, SearchResult
from app.services.scraper import scraper_service
from app.services.stance_detection import stance_detector
from app.services.credibility_scoring import credibility_scorer
from app.services.sentiment_analysis import sentiment_analyzer
from app.services.verdict_engine import verdict_engine
from app.models.claim import Claim, Evidence, Verdict, ClaimStatus, VerdictLabel
from app.database.connection import get_db_context
from sqlalchemy import select


class VerificationPipeline:
    """Main verification pipeline orchestrator"""
    
    def __init__(self):
        self.max_evidence_sources = 10
    
    async def verify(self, claim_id: UUID) -> Dict[str, Any]:
        """
        Run complete verification pipeline
        
        Args:
            claim_id: UUID of the claim to verify
            
        Returns:
            dict: Complete verification result
        """
        async with get_db_context() as db:
            # Get claim from database
            result = await db.execute(
                select(Claim).where(Claim.id == claim_id)
            )
            claim = result.scalar_one_or_none()
            
            if not claim:
                return {"error": "Claim not found"}
            
            # Update status
            claim.status = ClaimStatus.PROCESSING
            await db.commit()
            
            try:
                # Step 1: Extract claim information
                extracted = await claim_extractor.extract(claim.input_text)
                claim.extracted_claim = extracted.get("extracted_claim", claim.input_text)
                claim.claim_type = extracted.get("claim_type")
                claim.urgency_level = extracted.get("urgency_level")
                
                # Step 2: Generate search queries
                queries = await query_generator.generate(claim.input_text, extracted)
                
                # Step 3: Search for evidence
                all_results = []
                for query in queries[:5]:
                    results = await search_service.search(query, self.max_evidence_sources)
                    all_results.extend(results)
                
                # Deduplicate by URL
                seen_urls = set()
                unique_results = []
                for r in all_results:
                    if r.url not in seen_urls:
                        seen_urls.add(r.url)
                        unique_results.append(r)
                
                evidence_list = []
                
                # Step 4: Process each result
                for search_result in unique_results[:self.max_evidence_sources]:
                    evidence_data = await self._process_evidence(
                        search_result,
                        claim.input_text
                    )
                    
                    if evidence_data["content"]:
                        # Save to database
                        evidence = Evidence(
                            claim_id=claim.id,
                            source_name=evidence_data["source"],
                            source_url=evidence_data["url"],
                            source_domain=evidence_data["domain"],
                            publish_date=evidence_data.get("publish_date"),
                            title=evidence_data["title"],
                            content=evidence_data["content"],
                            stance=evidence_data["stance"],
                            credibility_score=evidence_data["credibility_score"],
                            sentiment_score=evidence_data.get("sentiment_score", 0.0),
                            emotional_intensity=evidence_data.get("emotional_intensity", 0.0)
                        )
                        db.add(evidence)
                        await db.flush()
                        
                        evidence_list.append({
                            **evidence_data,
                            "id": str(evidence.id)
                        })
                
                # Step 5: Generate verdict
                verdict_result = await verdict_engine.generate_verdict(
                    claim.input_text,
                    evidence_list
                )
                
                # Save verdict
                verdict = Verdict(
                    claim_id=claim.id,
                    verdict_label=VerdictLabel(verdict_result["verdict"]),
                    confidence_score=verdict_result["confidence"],
                    reasoning=verdict_result.get("reasoning", ""),
                    supporting_sources=verdict_result.get("supporting_sources", 0),
                    refuting_sources=verdict_result.get("refuting_sources", 0),
                    neutral_sources=verdict_result.get("neutral_sources", 0)
                )
                db.add(verdict)
                
                # Update claim status
                claim.status = ClaimStatus.COMPLETED
                claim.updated_at = datetime.utcnow()
                
                await db.commit()
                
                return {
                    "claim_id": str(claim.id),
                    "status": "completed",
                    "extracted": extracted,
                    "queries": queries,
                    "evidence_count": len(evidence_list),
                    "verdict": verdict_result
                }
                
            except Exception as e:
                claim.status = ClaimStatus.FAILED
                await db.commit()
                return {
                    "error": str(e),
                    "status": "failed"
                }
    
    async def _process_evidence(
        self,
        search_result: SearchResult,
        claim: str
    ) -> Dict[str, Any]:
        """Process a single evidence source"""
        # Scrape content
        scraped = await scraper_service.scrape(search_result.url)
        
        # Get credibility score
        credibility = credibility_scorer.score(
            scraped["domain"],
            scraped.get("publish_date")
        )
        
        # Detect stance
        stance_result = await stance_detector.detect(
            claim,
            scraped["content"],
            scraped["title"]
        )
        
        # Analyze sentiment
        sentiment = sentiment_analyzer.analyze(scraped["content"])
        
        return {
            "title": scraped["title"],
            "content": scraped["content"],
            "url": search_result.url,
            "source": scraped["source"],
            "domain": scraped["domain"],
            "publish_date": scraped.get("publish_date"),
            "stance": stance_result["stance"],
            "stance_confidence": stance_result.get("confidence", 0.5),
            "credibility_score": credibility["credibility_score"],
            "sentiment_score": sentiment["sentiment"],
            "emotional_intensity": sentiment["emotional_intensity"],
            "is_clickbait": sentiment.get("is_clickbait", False)
        }
    
    async def quick_verify(self, claim_text: str) -> Dict[str, Any]:
        """
        Quick verification without database storage
        
        Args:
            claim_text: Text to verify
            
        Returns:
            dict: Quick verification result
        """
        try:
            # Extract claim
            extracted = await claim_extractor.extract(claim_text)
            
            # Generate queries
            queries = await query_generator.generate(claim_text, extracted)
            
            # Search
            all_results = []
            for query in queries[:3]:
                results = await search_service.search(query, 5)
                all_results.extend(results)
            
            # Deduplicate
            seen_urls = set()
            unique_results = []
            for r in all_results:
                if r.url not in seen_urls:
                    seen_urls.add(r.url)
                    unique_results.append(r)
            
            # Process evidence
            evidence_list = []
            for search_result in unique_results[:5]:
                evidence_data = await self._process_evidence(search_result, claim_text)
                if evidence_data["content"]:
                    evidence_list.append(evidence_data)
            
            # Generate verdict
            verdict = await verdict_engine.generate_verdict(claim_text, evidence_list)
            
            return {
                "claim": claim_text,
                "extracted": extracted,
                "queries": queries,
                "evidence": evidence_list,
                "verdict": verdict
            }
            
        except Exception as e:
            return {
                "error": str(e),
                "claim": claim_text
            }


# Singleton instance
verification_pipeline = VerificationPipeline()
