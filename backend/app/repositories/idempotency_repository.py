from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.models import IdempotencyKey


class IdempotencyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, key: str) -> IdempotencyKey | None:
        stmt = select(IdempotencyKey).where(IdempotencyKey.key == key)
        return self.db.scalar(stmt)

    def create(
        self,
        *,
        key: str,
        request_hash: str,
        response_status: int,
        response_body: dict,
    ) -> IdempotencyKey:
        record = IdempotencyKey(
            key=key,
            request_hash=request_hash,
            response_status=response_status,
            response_body=response_body,
        )
        self.db.add(record)
        self.db.flush()
        return record
