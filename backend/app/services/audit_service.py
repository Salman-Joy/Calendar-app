from app.core.security import ApiKeyPrincipal
from app.repositories.audit_repository import AuditRepository


class AuditService:
    def __init__(self, audit_repo: AuditRepository) -> None:
        self.audit_repo = audit_repo

    def record(self, principal: ApiKeyPrincipal, action: str, entity_type: str, entity_id: str, payload: dict) -> None:
        self.audit_repo.create(
            actor_type="api_key",
            actor_id=str(principal.api_key_id),
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            payload=payload,
        )
