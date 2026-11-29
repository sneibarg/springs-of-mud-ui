class AgentIntegrationError(RuntimeError):
    """Safe, local integration failure suitable for a UI status message."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
