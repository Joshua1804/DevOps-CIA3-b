import secrets
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Account, Transaction, User
from ..schemas import AccountOut, DepositIn, TransactionOut
from ..security import current_user

router = APIRouter(prefix="/accounts", tags=["accounts"])


def owned_account(account_id: int, user: User, db: Session) -> Account:
    acct = db.get(Account, account_id)
    if acct is None or acct.user_id != user.id:  # 404 avoids leaking existence
        raise HTTPException(404, "Account not found")
    return acct


@router.post("", response_model=AccountOut, status_code=201)
def open_account(user: User = Depends(current_user), db: Session = Depends(get_db)):
    acct = Account(user_id=user.id, number="".join(secrets.choice("0123456789") for _ in range(12)))
    db.add(acct)
    db.commit()
    return acct


@router.get("", response_model=List[AccountOut])
def list_accounts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Account).where(Account.user_id == user.id)).all()


@router.get("/{account_id}", response_model=AccountOut)
def get_account(account_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return owned_account(account_id, user, db)


@router.post("/{account_id}/deposit", response_model=AccountOut)
def deposit(account_id: int, body: DepositIn, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    """Simulated cash-in; stands in for an external funding source."""
    acct = owned_account(account_id, user, db)
    acct.balance_cents += body.amount_cents
    db.add(Transaction(kind="deposit", status="completed", to_account_id=acct.id,
                       amount_cents=body.amount_cents))
    db.commit()
    return acct


@router.get("/{account_id}/transactions", response_model=List[TransactionOut])
def history(account_id: int, limit: int = 50, user: User = Depends(current_user),
            db: Session = Depends(get_db)):
    acct = owned_account(account_id, user, db)
    q = (select(Transaction)
         .where(or_(Transaction.from_account_id == acct.id, Transaction.to_account_id == acct.id))
         .order_by(Transaction.id.desc()).limit(min(limit, 200)))
    return db.scalars(q).all()
