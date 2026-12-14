"""Escolhe qual provedor de IA o app usa, conforme a variável PROVEDOR_IA do .env."""

import os

from dotenv import load_dotenv

load_dotenv()


def provedor_atual() -> str:
    return os.getenv("PROVEDOR_IA", "groq").strip().lower()


def criar_cliente(api_key: str | None = None):
    """
    Devolve um cliente com os métodos `gerar_resposta(prompt)` e
    `conversar(mensagens, instrucao_sistema)`.
    """
    provedor = provedor_atual()
    if provedor == "groq":
        from app.groq_client import GroqClient

        return GroqClient(api_key=api_key)
    if provedor == "gemini":
        from app.gemini_client import GeminiClient

        return GeminiClient(api_key=api_key)
    raise ValueError(f"PROVEDOR_IA desconhecido: '{provedor}'. Use 'groq' ou 'gemini'.")
