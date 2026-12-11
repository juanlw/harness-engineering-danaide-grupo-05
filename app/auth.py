import base64
import hashlib
import hmac
import os


def _secret() -> bytes:
    return os.environ["TOKEN_SECRET"].encode()


def issue_token(client_name: str) -> str:
    payload = base64.urlsafe_b64encode(client_name.encode()).decode().rstrip("=")
    signature = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{signature}"


def client_from_token(token: str) -> str | None:
    payload, separator, signature = token.rpartition(".")
    if not separator or not payload or not signature:
        return None
    expected = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        return None
    padding = "=" * (-len(payload) % 4)
    try:
        name = base64.urlsafe_b64decode(f"{payload}{padding}".encode()).decode()
    except (ValueError, UnicodeDecodeError):
        return None
    if name == "":
        return None
    return name
