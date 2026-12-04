import logging
from functools import cached_property
from time import sleep

from groq import APIConnectionError as GroqConnectionError
from httpx import TransportError as HttpxTransportError
from httpx2 import TransportError as Httpx2TransportError
from openai import APIConnectionError as OpenAIConnectionError

from football_project.genai.config import LLMConfig
from football_project.genai.factory import create_provider
from football_project.genai.interfaces.llm_provider import LLMProvider

logger = logging.getLogger(__name__)

LLM_UNAVAILABLE = "El análisis de IA no está disponible en este momento."


class LLMError(RuntimeError):
    """El proveedor no ha podido generar una respuesta."""


class LLMClient:
    def __init__(self, provider: LLMProvider | None = None):
        self._provider = provider

    @cached_property
    def provider(self) -> LLMProvider:
        try:
            return self._provider if self._provider is not None else create_provider()
        except Exception as exc:
            logger.warning("Configuración del LLM no disponible (%s)", type(exc).__name__)
            raise LLMError(LLM_UNAVAILABLE) from exc

    def _call(self, generate, *args, **kwargs):
        retries = max(0, LLMConfig.MAX_RETRIES)
        delay = 0.5
        for attempt in range(retries + 1):
            try:
                return generate(*args, **kwargs)
            except Exception as exc:
                status = getattr(exc, "status_code", None)
                if status is None:
                    status = getattr(getattr(exc, "response", None), "status_code", None)
                transient = (
                    isinstance(
                        exc,
                        (
                            GroqConnectionError,
                            OpenAIConnectionError,
                            HttpxTransportError,
                            Httpx2TransportError,
                            TimeoutError,
                            ConnectionError,
                        ),
                    )
                    or status in (408, 429)
                    or (isinstance(status, int) and 500 <= status < 600)
                )
                if not transient or attempt == retries:
                    logger.warning("Falló la generación del LLM (%s, HTTP %s)", type(exc).__name__, status)
                    raise LLMError(LLM_UNAVAILABLE) from exc
                sleep(delay)
                delay = min(delay * 2, 2)

    def generate(self, messages: list[dict]) -> str:
        return self._call(self.provider.generate, messages)

    def generate_with_tools(self, messages, tools=None, max_tokens=None, temperature=None):
        if not hasattr(self.provider, "generate_with_tools"):
            raise NotImplementedError(
                "El proveedor no soporta tool calling. "
                "No se simularán llamadas a herramientas."
            )
        return self._call(
            self.provider.generate_with_tools,
            messages,
            tools=tools,
            max_tokens=max_tokens,
            temperature=temperature,
        )
