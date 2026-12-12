"""Short-lived proof that a browser tab was opened by this local launcher."""
from dataclasses import dataclass
import hmac
import re
import secrets
from time import monotonic


LOOPBACK = "127.0.0.1"
TICKET_SECONDS = 45
TICKET = re.compile(r"([0-9]{1,12})\.([A-Za-z0-9_-]{32})\.([a-f0-9]{64})")


@dataclass(frozen=True)
class LocalLaunch:
    instance_id: str
    port: int

    @property
    def authority(self) -> str:
        return f"{LOOPBACK}:{self.port}"

    @property
    def origin(self) -> str:
        return f"http://{self.authority}"

    def signature(self, secret: str, payload: str) -> str:
        signed = f"rehearsal.local-launch.v1\n{self.instance_id}\n{self.origin}\n{payload}"
        return hmac.digest(secret.encode(), signed.encode(), "sha256").hex()

    def mint(self, secret: str) -> str:
        payload = f"{int(monotonic()) + TICKET_SECONDS}.{secrets.token_urlsafe(24)}"
        return f"{payload}.{self.signature(secret, payload)}"

    def verify(self, secret: str, ticket: str, now: int) -> tuple[str, int] | None:
        match = TICKET.fullmatch(ticket)
        if match is None or len(secret.encode()) < 32:
            return None
        expiry, nonce, signature = match.groups()
        expires = int(expiry)
        if now < expires <= now + TICKET_SECONDS and hmac.compare_digest(
            signature, self.signature(secret, f"{expiry}.{nonce}"),
        ):
            return nonce, expires
        return None
