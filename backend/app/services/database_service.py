"""
Database service for equation and user management.

This module provides database operations for storing and retrieving
equations, users, and processing sessions with proper error handling.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.exc import SQLAlchemyError
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime, date, timezone, timedelta

from app.models.database import User, Equation, ProcessingSession, APIUsage
from app.models.schemas import (
    UserCreate, UserResponse, EquationCreate, EquationResponse,
    ConfidenceScores
)
from app.core.database import DatabaseService
from app.core.logging import get_logger, log_api_error

logger = get_logger(__name__)


class UserService(DatabaseService):
    """Service for user-related database operations."""
    
    async def create_user(self, user_data: UserCreate) -> Optional[UserResponse]:
        """Create a new user."""
        try:
            db_user = User(
                email=user_data.email,
                tier=user_data.tier,
                edu_verified=user_data.edu_verified
            )
            
            self.session.add(db_user)
            await self.session.commit()
            await self.session.refresh(db_user)
            
            logger.info("user_created", user_id=str(db_user.id), email=user_data.email)
            return UserResponse.model_validate(db_user)
            
        except SQLAlchemyError as e:
            await self.session.rollback()
            log_api_error(logger, e, "create_user", email=user_data.email)
            return None
    
    async def get_user_by_id(self, user_id: UUID) -> Optional[UserResponse]:
        """Get user by ID."""
        try:
            result = await self.session.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if user:
                return UserResponse.model_validate(user)
            return None
            
        except SQLAlchemyError as e:
            log_api_error(logger, e, "get_user_by_id", user_id=str(user_id))
            return None
    
    async def get_user_by_email(self, email: str) -> Optional[UserResponse]:
        """Get user by email."""
        try:
            result = await self.session.execute(
                select(User).where(User.email == email)
            )
            user = result.scalar_one_or_none()
            
            if user:
                return UserResponse.model_validate(user)
            return None
            
        except SQLAlchemyError as e:
            log_api_error(logger, e, "get_user_by_email", email=email)
            return None


class EquationService(DatabaseService):
    """Service for equation-related database operations."""
    
    async def create_equation(self, equation_data: EquationCreate) -> Optional[EquationResponse]:
        """Create and store a new processed equation."""
        try:
            db_equation = Equation(
                user_id=equation_data.user_id,
                latex_content=equation_data.latex_content,
                original_image_hash=equation_data.original_image_hash,
                confidence_scores=equation_data.confidence_scores.model_dump(),
                processing_time_ms=equation_data.processing_time_ms,
                provider=equation_data.provider
            )
            
            self.session.add(db_equation)
            await self.session.commit()
            await self.session.refresh(db_equation)
            
            logger.info(
                "equation_stored",
                equation_id=str(db_equation.id),
                user_id=str(equation_data.user_id) if equation_data.user_id else None,
                provider=equation_data.provider,
                confidence=equation_data.confidence_scores.overall
            )
            
            return EquationResponse.model_validate(db_equation)
            
        except SQLAlchemyError as e:
            await self.session.rollback()
            log_api_error(
                logger, e, "create_equation",
                user_id=str(equation_data.user_id) if equation_data.user_id else None,
                image_hash=equation_data.original_image_hash[:16]
            )
            return None
    
    async def get_equation_by_id(self, equation_id: UUID) -> Optional[EquationResponse]:
        """Get equation by ID."""
        try:
            result = await self.session.execute(
                select(Equation).where(Equation.id == equation_id)
            )
            equation = result.scalar_one_or_none()
            
            if equation:
                return EquationResponse.model_validate(equation)
            return None
            
        except SQLAlchemyError as e:
            log_api_error(logger, e, "get_equation_by_id", equation_id=str(equation_id))
            return None
    
    async def get_equations_by_user(
        self, 
        user_id: UUID, 
        limit: int = 50,
        offset: int = 0
    ) -> List[EquationResponse]:
        """Get equations for a user with pagination."""
        try:
            result = await self.session.execute(
                select(Equation)
                .where(Equation.user_id == user_id)
                .order_by(Equation.created_at.desc())
                .limit(limit)
                .offset(offset)
            )
            
            equations = result.scalars().all()
            return [EquationResponse.model_validate(eq) for eq in equations]
            
        except SQLAlchemyError as e:
            log_api_error(logger, e, "get_equations_by_user", user_id=str(user_id))
            return []
    
    async def get_equation_by_hash(self, image_hash: str) -> Optional[EquationResponse]:
        """Get equation by image hash for deduplication."""
        try:
            result = await self.session.execute(
                select(Equation)
                .where(Equation.original_image_hash == image_hash)
                .order_by(Equation.created_at.desc())
                .limit(1)
            )
            
            equation = result.scalar_one_or_none()
            if equation:
                logger.info("equation_found_by_hash", image_hash=image_hash[:16])
                return EquationResponse.model_validate(equation)
            return None
            
        except SQLAlchemyError as e:
            log_api_error(logger, e, "get_equation_by_hash", image_hash=image_hash[:16])
            return None
    
    async def update_equation_confidence(
        self, 
        equation_id: UUID, 
        confidence_scores: ConfidenceScores
    ) -> bool:
        """Update confidence scores for an equation (for feedback loops)."""
        try:
            result = await self.session.execute(
                select(Equation).where(Equation.id == equation_id)
            )
            equation = result.scalar_one_or_none()
            
            if equation:
                equation.confidence_scores = confidence_scores.model_dump()
                await self.session.commit()
                logger.info("equation_confidence_updated", equation_id=str(equation_id))
                return True
            
            return False
            
        except SQLAlchemyError as e:
            await self.session.rollback()
            log_api_error(logger, e, "update_equation_confidence", equation_id=str(equation_id))
            return False


class ProcessingSessionService(DatabaseService):
    """Service for tracking processing sessions and rate limiting."""
    
    async def get_or_create_session(self, user_id: UUID, session_date: date) -> Optional[ProcessingSession]:
        """Get or create a processing session for rate limiting."""
        try:
            # Try to get existing session
            result = await self.session.execute(
                select(ProcessingSession).where(
                    and_(
                        ProcessingSession.user_id == user_id,
                        ProcessingSession.session_date == session_date
                    )
                )
            )
            
            session = result.scalar_one_or_none()
            
            if not session:
                # Create new session
                session = ProcessingSession(
                    user_id=user_id,
                    session_date=session_date,
                    equations_processed=0
                )
                self.session.add(session)
                await self.session.commit()
                await self.session.refresh(session)
                
                logger.info("processing_session_created", user_id=str(user_id), date=str(session_date))
            
            return session
            
        except SQLAlchemyError as e:
            await self.session.rollback()
            log_api_error(logger, e, "get_or_create_session", user_id=str(user_id))
            return None
    
    async def increment_session_count(self, user_id: UUID, session_date: date) -> bool:
        """Increment the equation count for a processing session."""
        try:
            session = await self.get_or_create_session(user_id, session_date)
            if session:
                session.equations_processed += 1
                await self.session.commit()
                
                logger.info(
                    "session_count_incremented",
                    user_id=str(user_id),
                    count=session.equations_processed
                )
                return True
            return False
            
        except SQLAlchemyError as e:
            await self.session.rollback()
            log_api_error(logger, e, "increment_session_count", user_id=str(user_id))
            return False


class APIUsageService(DatabaseService):
    """Service for tracking API usage and analytics."""
    
    async def log_api_call(
        self,
        user_id: Optional[UUID],
        endpoint: str,
        response_time_ms: int,
        status_code: int
    ) -> bool:
        """Log an API call for monitoring and analytics."""
        try:
            usage_record = APIUsage(
                user_id=user_id,
                endpoint=endpoint,
                response_time_ms=response_time_ms,
                status_code=status_code
            )
            
            self.session.add(usage_record)
            await self.session.commit()
            return True
            
        except SQLAlchemyError as e:
            await self.session.rollback()
            log_api_error(
                logger, e, "log_api_call",
                user_id=str(user_id) if user_id else None,
                endpoint=endpoint
            )
            return False
    
    async def get_usage_stats(
        self,
        user_id: Optional[UUID] = None,
        days: int = 7
    ) -> Dict[str, Any]:
        """Get usage statistics for monitoring."""
        try:
            # Calculate date range
            start_date = datetime.now(timezone.utc).date() - timedelta(days=days)
            
            # Build query
            query = select(
                func.count(APIUsage.id).label('total_calls'),
                func.avg(APIUsage.response_time_ms).label('avg_response_time'),
                func.count(APIUsage.id).filter(APIUsage.status_code >= 400).label('error_count')
            ).where(APIUsage.created_at >= start_date)
            
            if user_id:
                query = query.where(APIUsage.user_id == user_id)
            
            result = await self.session.execute(query)
            row = result.first()
            
            return {
                'total_calls': row.total_calls or 0,
                'avg_response_time_ms': float(row.avg_response_time) if row.avg_response_time else 0.0,
                'error_count': row.error_count or 0,
                'error_rate': (row.error_count / row.total_calls) if row.total_calls > 0 else 0.0,
                'period_days': days
            }
            
        except SQLAlchemyError as e:
            log_api_error(logger, e, "get_usage_stats", user_id=str(user_id) if user_id else None)
            return {
                'total_calls': 0,
                'avg_response_time_ms': 0.0,
                'error_count': 0,
                'error_rate': 0.0,
                'period_days': days
            }


# Convenience functions for dependency injection
async def get_user_service(session: AsyncSession) -> UserService:
    """Get UserService instance."""
    return UserService(session)


async def get_equation_service(session: AsyncSession) -> EquationService:
    """Get EquationService instance."""
    return EquationService(session)


async def get_processing_session_service(session: AsyncSession) -> ProcessingSessionService:
    """Get ProcessingSessionService instance."""
    return ProcessingSessionService(session)


async def get_api_usage_service(session: AsyncSession) -> APIUsageService:
    """Get APIUsageService instance."""
    return APIUsageService(session)