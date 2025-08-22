"""
SQLAlchemy database models for the handwriting-to-LaTeX converter.

This module defines all database tables and relationships matching the schema
design from the task context.
"""

from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Date, UniqueConstraint
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.types import TypeDecorator, CHAR, TEXT
import uuid
import json

# Custom UUID type for SQLite compatibility
class GUID(TypeDecorator):
    """Platform-independent UUID type."""
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            from sqlalchemy.dialects.postgresql import UUID
            return dialect.type_descriptor(UUID())
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == 'postgresql':
            return str(value)
        else:
            if not isinstance(value, uuid.UUID):
                return str(uuid.UUID(value))
            else:
                return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        else:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(value)
            return value

# Custom JSON type for SQLite compatibility
class JSONField(TypeDecorator):
    """Platform-independent JSON type."""
    impl = TEXT
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            from sqlalchemy.dialects.postgresql import JSONB
            return dialect.type_descriptor(JSONB())
        else:
            return dialect.type_descriptor(TEXT())

    def process_bind_param(self, value, dialect):
        if value is not None:
            value = json.dumps(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            value = json.loads(value)
        return value

Base = declarative_base()


class User(Base):
    """User model for storing user account information."""
    
    __tablename__ = "users"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    tier = Column(String(20), nullable=False, default="free")
    edu_verified = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    equations = relationship("Equation", back_populates="user", cascade="all, delete-orphan")
    processing_sessions = relationship("ProcessingSession", back_populates="user", cascade="all, delete-orphan")
    api_usage = relationship("APIUsage", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', tier='{self.tier}')>"


class Equation(Base):
    """Equation model for storing processed OCR results."""
    
    __tablename__ = "equations"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    latex_content = Column(Text, nullable=False)
    original_image_hash = Column(String(64), nullable=False, index=True)
    confidence_scores = Column(JSONField(), nullable=False)
    processing_time_ms = Column(Integer, nullable=True)
    provider = Column(String(20), nullable=False)  # 'mathpix' or 'google'
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", back_populates="equations")
    
    def __repr__(self):
        return f"<Equation(id={self.id}, provider='{self.provider}', confidence={self.confidence_scores.get('overall', 0):.2f})>"


class ProcessingSession(Base):
    """Processing session model for rate limiting tracking."""
    
    __tablename__ = "processing_sessions"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_date = Column(Date, server_default=func.current_date(), nullable=False)
    equations_processed = Column(Integer, default=0, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="processing_sessions")
    
    # Unique constraint on user_id and session_date
    __table_args__ = (
        UniqueConstraint("user_id", "session_date", name="uq_processing_session_user_date"),
    )
    
    def __repr__(self):
        return f"<ProcessingSession(id={self.id}, user_id={self.user_id}, date={self.session_date}, processed={self.equations_processed})>"


class APIUsage(Base):
    """API usage tracking model for monitoring and analytics."""
    
    __tablename__ = "api_usage"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    endpoint = Column(String(100), nullable=False)
    response_time_ms = Column(Integer, nullable=True)
    status_code = Column(Integer, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", back_populates="api_usage")
    
    def __repr__(self):
        return f"<APIUsage(id={self.id}, endpoint='{self.endpoint}', status={self.status_code})>"


class CorrectionRecord(Base):
    """Model for tracking OCR corrections and their effectiveness."""
    
    __tablename__ = "correction_records"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4, index=True)
    equation_id = Column(GUID(), ForeignKey("equations.id", ondelete="CASCADE"), nullable=False, index=True)
    correction_type = Column(String(50), nullable=False, index=True)
    original_text = Column(Text, nullable=False)
    corrected_text = Column(Text, nullable=False)
    confidence = Column(Integer, nullable=False)  # Store as integer (0-100) for consistency
    position_start = Column(Integer, nullable=True)
    position_end = Column(Integer, nullable=True)
    reasoning = Column(Text, nullable=False)
    applied = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    equation = relationship("Equation", back_populates="corrections")
    
    def __repr__(self):
        return f"<CorrectionRecord(id={self.id}, type='{self.correction_type}', applied={self.applied})>"


class UserFeedback(Base):
    """Model for storing user feedback on OCR results and corrections."""
    
    __tablename__ = "user_feedback"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    equation_id = Column(GUID(), ForeignKey("equations.id", ondelete="CASCADE"), nullable=False, index=True)
    correction_id = Column(GUID(), ForeignKey("correction_records.id", ondelete="SET NULL"), nullable=True, index=True)
    feedback_type = Column(String(20), nullable=False)  # 'accepted', 'rejected', 'suggested'
    original_result = Column(Text, nullable=False)
    user_preferred = Column(Text, nullable=False)
    confidence_rating = Column(Integer, nullable=True)  # 1-5 scale
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    user = relationship("User", back_populates="feedback")
    equation = relationship("Equation", back_populates="feedback")
    correction = relationship("CorrectionRecord")
    
    def __repr__(self):
        return f"<UserFeedback(id={self.id}, type='{self.feedback_type}', rating={self.confidence_rating})>"


class ProcessingMetrics(Base):
    """Model for storing processing metrics and analytics."""
    
    __tablename__ = "processing_metrics"
    
    id = Column(GUID(), primary_key=True, default=uuid.uuid4, index=True)
    date = Column(Date, server_default=func.current_date(), nullable=False, index=True)
    provider = Column(String(20), nullable=False)
    total_requests = Column(Integer, default=0, nullable=False)
    successful_corrections = Column(Integer, default=0, nullable=False)
    confidence_improvements = Column(Integer, default=0, nullable=False)  # Store as integer (average * 100)
    processing_time_avg = Column(Integer, default=0, nullable=False)  # Average processing time in ms
    risk_level_distribution = Column(JSONField(), nullable=False, default=lambda: {})
    correction_type_distribution = Column(JSONField(), nullable=False, default=lambda: {})
    manual_review_rate = Column(Integer, default=0, nullable=False)  # Percentage as integer (0-100)
    user_satisfaction_avg = Column(Integer, nullable=True)  # Average rating * 20 (1-5 scale -> 20-100)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Unique constraint on date and provider
    __table_args__ = (
        UniqueConstraint("date", "provider", name="uq_processing_metrics_date_provider"),
    )
    
    def __repr__(self):
        return f"<ProcessingMetrics(id={self.id}, date={self.date}, provider='{self.provider}')>"


# Update existing models to include new relationships
# Add to User model
User.feedback = relationship("UserFeedback", back_populates="user", cascade="all, delete-orphan")

# Add to Equation model  
Equation.corrections = relationship("CorrectionRecord", back_populates="equation", cascade="all, delete-orphan")
Equation.feedback = relationship("UserFeedback", back_populates="equation", cascade="all, delete-orphan")


# Indexes for performance optimization
from sqlalchemy import Index

# Existing indexes
Index('idx_equations_user_created', Equation.user_id, Equation.created_at.desc())
Index('idx_equations_image_hash', Equation.original_image_hash)
Index('idx_processing_sessions_user_date', ProcessingSession.user_id, ProcessingSession.session_date)
Index('idx_api_usage_user_created', APIUsage.user_id, APIUsage.created_at)

# New indexes for correction tracking
Index('idx_corrections_equation_type', CorrectionRecord.equation_id, CorrectionRecord.correction_type)
Index('idx_corrections_applied_created', CorrectionRecord.applied, CorrectionRecord.created_at.desc())
Index('idx_feedback_user_equation', UserFeedback.user_id, UserFeedback.equation_id)
Index('idx_feedback_type_created', UserFeedback.feedback_type, UserFeedback.created_at.desc())
Index('idx_metrics_date_provider', ProcessingMetrics.date, ProcessingMetrics.provider)