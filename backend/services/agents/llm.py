"""Chat model factory shared by every LangGraph node.

Which model is used:

  1. GROQ_API_KEY set - Groq, with the model named by GROQ_MODEL
     (default openai/gpt-oss-120b).
  2. LLM_MODEL set - overrides it with any LangChain "provider:model", e.g.
         LLM_MODEL=google_genai:gemini-2.5-flash  (pip install langchain-google-genai, GOOGLE_API_KEY)
         LLM_MODEL=openai:gpt-4o                  (pip install langchain-openai, OPENAI_API_KEY)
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
STRUCTURED_ATTEMPTS = 3


class AgentConfigError(RuntimeError):
    """The LLM is not configured (missing key, unknown model, missing package)."""


def resolve_model() -> str:
    if os.getenv("LLM_MODEL"):
        return os.environ["LLM_MODEL"]
    if os.getenv("GROQ_API_KEY"):
        return f"groq:{os.getenv('GROQ_MODEL') or DEFAULT_GROQ_MODEL}"
    raise AgentConfigError("No LLM is configured. Set GROQ_API_KEY (or LLM_MODEL) in backend/.env.")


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
    # Providers occasionally emit JSON that fails their own schema check (seen on
    # Groq as a 400 "tool_use_failed"); a fresh attempt almost always succeeds.
    return llm.with_structured_output(schema).with_retry(stop_after_attempt=STRUCTURED_ATTEMPTS)


def message_text(message) -> str:
    """Plain text of an AI message, whatever content-block shape the provider returns."""
    return str(message.text).strip()
