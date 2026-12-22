"""Optional external AI provider: off unless ALLOW_EXTERNAL_AI=1."""

from app.ai_providers.base import BaseProvider, ProviderError
from app.core.config import get_settings


class ExternalProvider(BaseProvider):
    def propose(self, selection_text: str, instruction: str, scenario: str = "NORMAL") -> str:
        settings = get_settings()
        if not settings.allow_external_ai:
            raise ProviderError("External AI is turned off for this workspace.")
        raise ProviderError("No external AI service is configured in this prototype.")
