"""Money-moving logic, isolated from HTTP so it can be tested directly."""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .metrics import TRANSFERS
from .models import Account, Transaction


class TransferError(Exception):
    def __init__(self, reason: str, message: str, status_code: int = 422):
        self.reason, self.message, self.status_code = reason, message, status_code


def _record_failure(db: Session, reason: str, src: Account, dst: Optional[Account],
                    amount: int, key: Optional[str]) -> None:
    TRANSFERS.labels("failed", reason).inc()
    db.rollback()
    db.add(Transaction(kind="transfer", status="failed", reason=reason,
                       from_account_id=src.id, to_account_id=dst.id if dst else None,
                       amount_cents=amount, idempotency_key=None))
    db.commit()


def transfer(db: Session, src: Account, dst_number: str, amount: int,
             idempotency_key: Optional[str]) -> Transaction:
    if idempotency_key:
        existing = db.scalar(select(Transaction).where(
            Transaction.idempotency_key == idempotency_key))
        if existing:  # replayed request: return the original result
            return existing

    dst = db.scalar(select(Account).where(Account.number == dst_number))
    if dst is None:
        _record_failure(db, "destination_not_found", src, None, amount, idempotency_key)
        raise TransferError("destination_not_found", "Destination account not found", 404)
    if dst.id == src.id:
        _record_failure(db, "same_account", src, dst, amount, idempotency_key)
        raise TransferError("same_account", "Cannot transfer to the same account")

    # Lock rows in a stable order to avoid deadlocks (no-op on SQLite).
    first, second = sorted((src.id, dst.id))
    locked = {a.id: a for a in db.scalars(
        select(Account).where(Account.id.in_((first, second)))
        .order_by(Account.id).with_for_update())}
    src, dst = locked[src.id], locked[dst.id]

    if src.balance_cents < amount:
        _record_failure(db, "insufficient_funds", src, dst, amount, idempotency_key)
        raise TransferError("insufficient_funds", "Insufficient funds")

    src.balance_cents -= amount
    dst.balance_cents += amount
    tx = Transaction(kind="transfer", status="completed", from_account_id=src.id,
                     to_account_id=dst.id, amount_cents=amount,
                     idempotency_key=idempotency_key)
    db.add(tx)
    try:
        db.commit()
    except IntegrityError:  # concurrent duplicate idempotency key
        db.rollback()
        return db.scalar(select(Transaction).where(
            Transaction.idempotency_key == idempotency_key))
    TRANSFERS.labels("completed", "none").inc()
    return tx
