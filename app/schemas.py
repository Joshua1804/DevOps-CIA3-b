from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AccountOut(BaseModel):
    id: int
    number: str
    balance_cents: int


class DepositIn(BaseModel):
    amount_cents: int = Field(gt=0, le=100_000_000)


class TransferIn(BaseModel):
    from_account_id: int
    to_account_number: str
    amount_cents: int = Field(gt=0, le=100_000_000)


class TransactionOut(BaseModel):
    id: int
    kind: str
    status: str
    reason: Optional[str]
    from_account_id: Optional[int]
    to_account_id: Optional[int]
    amount_cents: int
    created_at: datetime
