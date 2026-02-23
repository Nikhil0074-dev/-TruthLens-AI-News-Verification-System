"""
Database models for the verification system
"""
from sqlalchemy import Column, String, Text, Integer, Float, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
import enum

# Import Base from connection.py to avoid duplicate Base instances
from app.database.connection import Base


class ClaimStatus(str, enum.Enum):
    """Status of claim processing"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VerdictLabel(str, enum.Enum):
    """Possible verdict outcomes"""
    TRUE = "true"
    FALSE = "false"
    MISLEADING = "misleading"
    UNVERIFIED = "unverified"


class Claim(Base):
    """Claim submitted for verification"""
    __tablename__ = "claims"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    input_text = Column(Text, nullable=False)
    extracted_claim = Column(Text, nullable=True)
    claim_type = Column(String(100), nullable=True)
    urgency_level = Column(String(50), nullable=True)
    status = Column(SQLEnum(ClaimStatus), default=ClaimStatus.PENDING)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    evidence = relationship("Evidence", back_populates="claim", cascade="all, delete-orphan")
    verdict = relationship("Verdict", back_populates="claim", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Claim(id={self.id}, input_text={self.input_text[:50]}..., status={self.status})>"


class Evidence(Base):
    """Evidence collected for a claim"""
    __tablename__ = "evidence"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id"), nullable=False)
    source_name = Column(String(255), nullable=True)
    source_url = Column(Text, nullable=False)
    source_domain = Column(String(255), nullable=True)
    publish_date = Column(DateTime, nullable=True)
    title = Column(Text, nullable=True)
    content = Column(Text, nullable=True)
    stance = Column(String(50), nullable=True)  # supports, refutes, neutral
    credibility_score = Column(Integer, default=5)
    sentiment_score = Column(Float, default=0.0)
    emotional_intensity = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    claim = relationship("Claim", back_populates="evidence")
    
    def __repr__(self):
        return f"<Evidence(id={self.id}, source={self.source_name}, stance={self.stance})>"


class Verdict(Base):
    """Verdict result for a claim"""
    __tablename__ = "verdicts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(UUID(as_uuid=True), ForeignKey("claims.id"), nullable=False)
    verdict_label = Column(SQLEnum(VerdictLabel), nullable=False)
    confidence_score = Column(Integer, nullable=False)  # 0-100
    reasoning = Column(Text, nullable=True)
    supporting_sources = Column(Integer, default=0)
    refuting_sources = Column(Integer, default=0)
    neutral_sources = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    claim = relationship("Claim", back_populates="verdict")
    
    def __repr__(self):
        return f"<Verdict(id={self.id}, label={self.verdict_label}, confidence={self.confidence_score})>"


class User(Base):
    """User model for authentication"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False)
    username = Column(String(100), unique=True, nullable=True)
    password_hash = Column(Text, nullable=False)
    role = Column(String(50), default="user")
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    claims = relationship("Claim", back_populates="user")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"
