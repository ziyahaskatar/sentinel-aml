from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    role: Literal["client", "analyst"] = "client"


class UserResponse(BaseModel):
    id: int
    username: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str


class TransactionRequest(BaseModel):
    account_id: str = Field(..., min_length=4, max_length=26, examples=["TR330006100519786457841326"])
    amount: float = Field(..., gt=0, description="İşlem tutarı", examples=[35000.0])
    currency: Literal["TRY", "USD", "EUR"] = "TRY"
    country_code: str = Field(..., min_length=2, max_length=2, examples=["TR"])
    merchant_category: str = Field(..., examples=["electronics"])
    is_new_device: bool = False


class ReviewUpdateRequest(BaseModel):
    review_status: Literal["APPROVED", "BLOCKED"]


class TransactionRecordResponse(BaseModel):
    id: int
    account_id: str
    amount: float
    currency: str
    country_code: str
    merchant_category: str
    is_new_device: bool
    risk_score: int
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    flagged: bool
    review_status: str
    reasons: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)