import hashlib
import hmac
import secrets
from dataclasses import dataclass

from app.core.config import get_settings

KEY_PREFIX = "ck_live"


@dataclass(slots=True)
class ApiKeyPrincipal:
    api_key_id: str
    name: str
    scopes: set[str]



def hash_api_key(raw_key: str) -> str:
    salt = get_settings().api_key_hash_salt
    return hashlib.sha256(f"{salt}:{raw_key}".encode("utf-8")).hexdigest()



def generate_api_key() -> tuple[str, str, str]:
    prefix = secrets.token_hex(4)
    secret = secrets.token_urlsafe(32)
    raw_key = f"{KEY_PREFIX}_{prefix}.{secret}"
    return raw_key, prefix, hash_api_key(raw_key)



def extract_prefix(raw_key: str) -> str | None:
    if not raw_key.startswith(f"{KEY_PREFIX}_") or "." not in raw_key:
        return None
    chunk = raw_key.split("_", 2)[-1]
    return chunk.split(".", 1)[0] if "." in chunk else None



def is_key_match(raw_key: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_api_key(raw_key), expected_hash)



def ensure_scopes(principal: ApiKeyPrincipal, required_scopes: set[str]) -> None:
    if not required_scopes.issubset(principal.scopes):
        missing = sorted(required_scopes - principal.scopes)
        raise PermissionError(f"Missing scopes: {', '.join(missing)}")
