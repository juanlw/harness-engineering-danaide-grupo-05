import base64
import hashlib
import hmac
import json
import os

ROLES = frozenset({"client", "agent", "operations"})


def _secret() -> bytes:
    return os.environ["TOKEN_SECRET"].encode()


def issue_token(name: str, role: str = "client") -> str:
    if role not in ROLES:
        raise ValueError(f"rol inválido: {role}")
    payload = base64.urlsafe_b64encode(
        json.dumps({"name": name, "role": role}, separators=(",", ":")).encode()
    ).decode().rstrip("=")
    signature = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def user_from_token(token: str) -> dict | None:
    payload, separator, signature = token.rpartition(".")
    if not separator or not payload or not signature:
        return None
    expected = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return None
    padding = "=" * (-len(payload) % 4)
    try:
        data = json.loads(base64.urlsafe_b64decode(f"{payload}{padding}".encode()).decode())
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    name = data.get("name")
    role = data.get("role")
    if not isinstance(name, str) or name == "" or role not in ROLES:
        return None
    return {"name": name, "role": role}
