class AppError(Exception):
    status = 500
    code = "internal_error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class IndexEmpty(AppError):
    status = 409
    code = "index_empty"


class AgentError(AppError):
    status = 502
    code = "agent_error"


class AgentLoop(AgentError):
    code = "agent_loop"


class LLMUnavailable(AgentError):
    status = 503
    code = "llm_unavailable"


class LLMTimeout(AgentError):
    status = 504
    code = "llm_timeout"
