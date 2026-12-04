from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..schemas import TransactionOut, TransferIn
from ..security import current_user
from ..services import TransferError, transfer
from .accounts import owned_account

router = APIRouter(prefix="/transfers", tags=["transfers"])


@router.post("", response_model=TransactionOut, status_code=201)
def create_transfer(body: TransferIn, idempotency_key: Optional[str] = Header(default=None, max_length=64),
                    user: User = Depends(current_user), db: Session = Depends(get_db)):
    src = owned_account(body.from_account_id, user, db)
    try:
        return transfer(db, src, body.to_account_number, body.amount_cents, idempotency_key)
    except TransferError as e:
        raise HTTPException(e.status_code, {"reason": e.reason, "message": e.message})
