from __future__ import annotations

import hmac
import json
from dataclasses import dataclass

import httpx


@dataclass(frozen=True)
class PMTAHttpConfig:
    base_url: str
    token: str | None = None


class PMTAAdapter:
    """
    PowerMTA integration without SSH/paramiko.

    Supports:
    - Pull-based polling via PowerMTA HTTP Management API (provider-specific endpoints).
    - Push-based webhooks (recommended) via /api/v1/pmta/webhook.

    Note: PowerMTA deployments vary; keep the exact endpoint mapping configurable.
    """

    def __init__(self, cfg: PMTAHttpConfig):
        self._cfg = cfg

    async def fetch_recent_events(self) -> list[dict]:
        """
        Pull delivery/bounce events from PowerMTA HTTP Management API.

        This method is intentionally conservative because endpoint shape differs by version.
        Configure your PowerMTA to expose an endpoint that returns JSON events.
        """
        headers = {}
        if self._cfg.token:
            headers["Authorization"] = f"Bearer {self._cfg.token}"

        # Example expected endpoint (you can adapt via reverse proxy):
        # GET {base_url}/events?since=...  -> [{"status":"delivered","recipient":"...","msg_id":"..."}]
        url = f"{self._cfg.base_url.rstrip('/')}/events"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url, headers=headers)
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, list):
                raise ValueError("PMTA events endpoint must return a JSON array")
            return data


def verify_webhook(secret: str, body: bytes, signature: str | None) -> bool:
    """
    Simple HMAC verification for webhook payloads.
    Expected header: X-MailFlow-Signature: hex(hmac_sha256(secret, body))
    """
    if not signature:
        return False
    mac = hmac.new(secret.encode("utf-8"), body, digestmod="sha256").hexdigest()
    return hmac.compare_digest(mac, signature)


def parse_webhook(body: bytes) -> dict:
    return json.loads(body.decode("utf-8"))

