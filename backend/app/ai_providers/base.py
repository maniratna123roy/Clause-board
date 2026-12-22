"""Provider interface: the only code path that talks to an AI implementation."""


class ProviderError(RuntimeError):
    pass


class BaseProvider:
    def propose(self, selection_text: str, instruction: str, scenario: str = "NORMAL") -> str:
        raise NotImplementedError
