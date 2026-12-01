from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, JSON
from database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String(20), default="client", nullable=False)  # "client" veya "analyst"


class TransactionRecord(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    account_id = Column(String, index=True, nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), nullable=False)
    country_code = Column(String(2), nullable=False)
    merchant_category = Column(String, nullable=False)
    is_new_device = Column(Boolean, default=False, nullable=False)

    risk_score = Column(Integer, nullable=False)
    risk_level = Column(String(10), nullable=False)
    flagged = Column(Boolean, default=False, index=True, nullable=False)
    review_status = Column(String(20), default="CLEARED", nullable=False)  # CLEARED, PENDING_REVIEW, APPROVED, BLOCKED
    reasons = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=utc_now, index=True, nullable=False)