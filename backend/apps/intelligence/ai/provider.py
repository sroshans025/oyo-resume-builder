"""AI provider interface.

AI Resume Builder uses no third-party AI service. The only provider is the offline
rule/template assistant (apps.intelligence.ai.offline). The `AIProvider` interface and
the registry below remain so that a future *in-house* generative provider can be added
by implementing `generate` and registering it — run_task() then applies consent
gating, schema validation, fact checking and metadata-only logging to it automatically.
"""

from __future__ import annotations

from typing import TypeVar

from django.conf import settings
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class AIError(Exception):
    """Provider failed; the caller falls back to the offline assistant."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class AIProvider:
    name = "base"
    label = "AI provider"
    #: True for any provider that processes content outside the offline assistant. Such providers
    #: are only used for users who have given consent (Profile.ai_consent).
    is_external = True

    def available(self) -> bool:
        return False

    def generate(self, *, task: str, tone: str, user: str, schema: type[T]) -> T:
        raise NotImplementedError


class OfflineProvider(AIProvider):
    name = "offline"
    label = "Offline assistant (rule-based, built in)"
    is_external = False

    def available(self) -> bool:
        return True


#: name -> provider class. Add an in-house provider here (and set AI_PROVIDER) to enable it.
REGISTRY: dict[str, type[AIProvider]] = {"offline": OfflineProvider}
_PROVIDERS: dict[str, AIProvider] = {}


def get_provider() -> AIProvider:
    name = settings.AI_PROVIDER if settings.AI_PROVIDER in REGISTRY else "offline"
    if name not in _PROVIDERS:
        _PROVIDERS[name] = REGISTRY[name]()
    provider = _PROVIDERS[name]
    return provider if provider.available() else _PROVIDERS.setdefault("offline", OfflineProvider())


def provider_status() -> dict:
    p = get_provider()
    if p.name == "offline":
        configured = settings.AI_PROVIDER
        note = (
            "Writing help comes from the built-in offline assistant. No content is sent to any external service."
            if configured in ("", "offline")
            else f"AI provider '{configured}' is not available; using the built-in offline assistant."
        )
        return {
            "ok": True,
            "mode": "offline",
            "label": OfflineProvider.label,
            "model": None,
            "note": note,
            "external": False,
        }
    return {
        "ok": True,
        "mode": "ai",
        "label": p.label,
        "model": p.name,
        "external": True,
        "note": "An additional writing assistant is enabled. It is used only after you give consent in Settings.",
    }
