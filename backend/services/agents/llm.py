"""Chat model factory shared by every LangGraph node.

Which model is used, in order of precedence:

  1. LLM_MODEL - LangChain "provider:model" syntax, for any provider:
         LLM_MODEL=anthropic:claude-opus-5-5      (ANTHROPIC_API_KEY)
         LLM_MODEL=google_genai:gemini-2.5-flash  (pip install langchain-google-genai, GOOGLE_API_KEY)
  2. GROQ_API_KEY set - Groq, with the model named by GROQ_MODEL
     (default openai/gpt-oss-120b).
  3. Otherwise anthropic:claude-opus-5-5.
"""
import os
from functools import lru_cache
from typing import Type

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel

load_dotenv()

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_MODEL = "anthropic:claude-opus-5-5"
STRUCTURED_ATTEMPTS = 3


class AgentConfigError(RuntimeError):
    """The LLM is not configured (missing key, unknown model, missing package)."""


def resolve_model() -> str:
    if os.getenv("LLM_MODEL"):
        return os.environ["LLM_MODEL"]
    if os.getenv("GROQ_API_KEY"):
        return f"groq:{os.getenv('GROQ_MODEL') or DEFAULT_GROQ_MODEL}"
    return DEFAULT_MODEL


@lru_cache(maxsize=1)
def get_llm() -> BaseChatModel:
    model = resolve_model()
    try:
        return init_chat_model(model, timeout=180, max_retries=2)
    except Exception as e:
        raise AgentConfigError(
            f"Could not initialise LLM '{model}': {e}. "
            "Check the model name and the provider API key in backend/.env."
        ) from e


def structured(llm: BaseChatModel, schema: Type[BaseModel]):
    """Returns a runnable whose output is a validated `schema` instance."""
    # Current Claude models reject forced tool calls, so use native JSON-schema output there.
    kwargs = {"method": "json_schema"} if type(llm).__name__ == "ChatAnthropic" else {}
    # Providers occasionally emit JSON that fails their own schema check (seen on
    # Groq as a 400 "tool_use_failed"); a fresh attempt almost always succeeds.
    return llm.with_structured_output(schema, **kwargs).with_retry(stop_after_attempt=STRUCTURED_ATTEMPTS)


def message_text(message) -> str:
    """Plain text of an AI message, whatever content-block shape the provider returns."""
    return str(message.text).strip()
