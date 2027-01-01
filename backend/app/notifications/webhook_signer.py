"""Sign outbound alert webhooks with HMAC-SHA256."""

import hashlib
import hmac


def sign_payload(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
