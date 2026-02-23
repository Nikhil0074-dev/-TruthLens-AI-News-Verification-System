"""
API Routes for Claim Verification
"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.database.connection import get_db, get_db_context
from app.models.claim import Claim, Evidence, Verdict, ClaimStatus
from app.services.verification_pipeline import verification_pipeline
from sqlalchemy import select, desc

logger = logging.getLogger(__name__)

router = APIRouter()


class ClaimCreate(BaseModel):
    """Request model for creating a claim"""
    text: str = Field(..., min_length=1, max_length=5000, description="The claim to verify")


class ClaimResponse(BaseModel):
    """Response model for a claim"""
    id: str
    input_text: str
    extracted_claim: Optional[str] = None
    claim_type: Optional[str] = None
    urgency_level: Optional[str] = None
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class EvidenceResponse(BaseModel):
    """Response model for evidence"""
    id: str
    source_name: Optional[str]
    source_url: str
    source_domain: Optional[str]
    title: Optional[str]
    stance: Optional[str]
    credibility_score: int
    
    class Config:
        from_attributes = True


class VerdictResponse(BaseModel):
    """Response model for verdict"""
    verdict_label: str
    confidence_score: int
    reasoning: Optional[str]
    supporting_sources: int
    refuting_sources: int
    neutral_sources: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class ClaimDetailResponse(BaseModel):
    """Detailed response for a claim"""
    id: str
    input_text: str
    extracted_claim: Optional[str] = None
    claim_type: Optional[str] = None
    urgency_level: Optional[str] = None
    status: str
    created_at: datetime
    evidence: List[EvidenceResponse] = []
    verdict: Optional[VerdictResponse] = None


@router.post("/", response_model=ClaimResponse, status_code=status.HTTP_201_CREATED)
async def create_claim(
    claim_data: ClaimCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Submit a new claim for verification
    """
    # Create claim record
    claim = Claim(
        input_text=claim_data.text,
        status=ClaimStatus.PENDING
    )
    db.add(claim)
    await db.commit()
    await db.refresh(claim)
    
    # Start verification in background with proper error handling
    import asyncio
    
    async def run_verification_with_error_handling(claim_id: UUID):
        """Run verification with error handling and logging"""
        try:
            await verification_pipeline.verify(claim_id)
        except Exception as e:
            logger.error(f"Error processing claim {claim_id}: {str(e)}")
            # Update claim status to failed
            async with get_db_context() as db:
                result = await db.execute(
                    select(Claim).where(Claim.id == claim_id)
                )
                claim = result.scalar_one_or_none()
                if claim:
                    claim.status = ClaimStatus.FAILED
                    await db.commit()
    
    asyncio.create_task(run_verification_with_error_handling(claim.id))
    
    return ClaimResponse(
        id=str(claim.id),
        input_text=claim.input_text,
        extracted_claim=claim.extracted_claim,
        claim_type=claim.claim_type,
        urgency_level=claim.urgency_level,
        status=claim.status.value,
        created_at=claim.created_at
    )


@router.get("/", response_model=List[ClaimResponse])
async def list_claims(
    skip: int = 0,
    limit: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """
    List all claims
    """
    result = await db.execute(
        select(Claim)
        .order_by(desc(Claim.created_at))
        .offset(skip)
        .limit(limit)
    )
    claims = result.scalars().all()
    
    return [
        ClaimResponse(
            id=str(c.id),
            input_text=c.input_text,
            extracted_claim=c.extracted_claim,
            claim_type=c.claim_type,
            urgency_level=c.urgency_level,
            status=c.status.value,
            created_at=c.created_at
        )
        for c in claims
    ]


@router.get("/{claim_id}", response_model=ClaimDetailResponse)
async def get_claim(
    claim_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed information about a claim
    """
    result = await db.execute(
        select(Claim).where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Claim not found"
        )
    
    # Get evidence
    evidence_result = await db.execute(
        select(Evidence).where(Evidence.claim_id == claim_id)
    )
    evidence_list = evidence_result.scalars().all()
    
    # Get verdict
    verdict_result = await db.execute(
        select(Verdict).where(Verdict.claim_id == claim_id)
    )
    verdict = verdict_result.scalar_one_or_none()
    
    return ClaimDetailResponse(
        id=str(claim.id),
        input_text=claim.input_text,
        extracted_claim=claim.extracted_claim,
        claim_type=claim.claim_type,
        urgency_level=claim.urgency_level,
        status=claim.status.value,
        created_at=claim.created_at,
        evidence=[
            EvidenceResponse(
                id=str(e.id),
                source_name=e.source_name,
                source_url=e.source_url,
                source_domain=e.source_domain,
                title=e.title,
                stance=e.stance,
                credibility_score=e.credibility_score
            )
            for e in evidence_list
        ],
        verdict=VerdictResponse(
            verdict_label=verdict.verdict_label.value,
            confidence_score=verdict.confidence_score,
            reasoning=verdict.reasoning,
            supporting_sources=verdict.supporting_sources,
            refuting_sources=verdict.refuting_sources,
            neutral_sources=verdict.neutral_sources,
            created_at=verdict.created_at
        ) if verdict else None
    )


@router.post("/quick-verify")
async def quick_verify(
    claim_data: ClaimCreate
):
    """
    Quick verification without database storage
    """
    result = await verification_pipeline.quick_verify(claim_data.text)
    
    if "error" in result:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=result["error"]
        )
    
    return result
