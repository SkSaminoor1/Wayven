class AIError(Exception):
    """Base exception for all AI provider operations."""
    def __init__(self, message: str, provider: str = "unknown"):
        super().__init__(message)
        self.message = message
        self.provider = provider


class AIConfigurationError(AIError):
    """Raised when an AI provider configuration is invalid or missing credentials."""
    pass


class AIAuthenticationError(AIError):
    """Raised when an AI provider rejects authentication or credentials are invalid."""
    pass


class AITimeoutError(AIError):
    """Raised when an AI provider call times out."""
    pass


class AIProviderServiceError(AIError):
    """Raised when an external AI provider service fails or returns an error."""
    pass

