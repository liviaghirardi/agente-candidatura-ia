import os
import re

import groq
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()

# Tempo máximo (em segundos) de cada requisição à API
TIMEOUT_SEGUNDOS = int(os.getenv("GROQ_TIMEOUT", "60"))

# Temperatura baixa = respostas mais fiéis aos fatos (menos "criatividade" que leva a inventar)
TEMPERATURA = float(os.getenv("GROQ_TEMPERATURA", "0.3"))

# Códigos de erro em que vale a pena tentar outro modelo
CODIGOS_TENTAR_PROXIMO = (404, 413, 429, 500, 502, 503, 504)

# Modelos que não servem para conversa (áudio, moderação etc.)
TERMOS_NAO_CHAT = ("whisper", "guard", "tts", "playai", "orpheus", "prompt-guard", "safeguard", "allam")


class GroqClient:
    """Cliente do Groq com a mesma interface usada pelo resto do app."""

    def __init__(self, api_key: str | None = None):
        # Uma chave informada pelo usuário na interface tem prioridade sobre a do .env
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.model_name = os.getenv("MODELO_GROQ", "openai/gpt-oss-120b")
        # Modelos alternativos (separados por vírgula) usados se o principal estiver indisponível
        self.modelos_reserva = [
            m.strip()
            for m in os.getenv(
                "MODELOS_GROQ_RESERVA",
                "qwen/qwen3.8-27b,openai/gpt-oss-20b",
            ).split(",")
            if m.strip() and m.strip() != self.model_name
        ]

        if not self.api_key:
            raise ValueError(
                "A chave GROQ_API_KEY não foi configurada (no arquivo .env ou nos Secrets do deploy). "
                "Crie uma grátis em console.groq.com/keys."
            )

        self.client = groq.Groq(
            api_key=self.api_key,
            timeout=TIMEOUT_SEGUNDOS,
            max_retries=2,
        )

    def _modelos_disponiveis(self) -> list[str]:
        """Pergunta à API quais modelos de texto existem agora (a lista do Groq muda com frequência)."""
        try:
            ids = [m.id for m in self.client.models.list().data]
        except Exception:
            return []
        return [i for i in ids if not any(t in i.lower() for t in TERMOS_NAO_CHAT)]

    def _chamar(self, modelo: str, mensagens: list[dict]) -> str:
        resposta = self.client.chat.completions.create(
            model=modelo, messages=mensagens, temperature=TEMPERATURA
        )
        texto = resposta.choices[0].message.content or ""
        # Alguns modelos (ex.: Qwen) devolvem o raciocínio entre <think>...</think>; descartamos essa parte
        return re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()

    def _gerar(self, mensagens: list[dict]) -> str:
        """Chama o modelo principal e, se ele estiver indisponível, os modelos reserva."""
        ultimo_erro = None
        tentados: list[str] = []
        fila = [self.model_name, *self.modelos_reserva]
        buscou_lista = False

        while fila:
            modelo = fila.pop(0)
            if modelo in tentados:
                continue
            tentados.append(modelo)
            try:
                return self._chamar(modelo, mensagens)
            except groq.APIStatusError as e:
                ultimo_erro = e
                if e.status_code in (401, 403):
                    raise RuntimeError(
                        "Chave do Groq inválida ou sem permissão. Confira a GROQ_API_KEY."
                    ) from e
                if e.status_code not in CODIGOS_TENTAR_PROXIMO:
                    raise RuntimeError(f"Erro ao comunicar com a API do Groq: {e}") from e
                print(f"[GroqClient] Modelo '{modelo}' indisponível ({e.status_code}). Tentando o próximo...")
            except (groq.APIConnectionError, groq.APITimeoutError) as e:
                ultimo_erro = e
                print(f"[GroqClient] Falha de conexão com o modelo '{modelo}': {e}. Tentando o próximo...")

            # Se os modelos configurados acabaram, descobre outros disponíveis na conta
            if not fila and not buscou_lista:
                buscou_lista = True
                fila = [m for m in self._modelos_disponiveis() if m not in tentados][:3]

        raise RuntimeError(
            "Nenhum modelo do Groq respondeu. Você pode ter atingido o limite gratuito por minuto; "
            f"espere um pouco e tente novamente. Último erro: {ultimo_erro}"
        )

    def gerar_resposta(self, prompt: str) -> str:
        """Envia um prompt único e devolve o texto da resposta."""
        return self._gerar([{"role": "user", "content": prompt}])

    def conversar(self, mensagens: list[dict], instrucao_sistema: str) -> str:
        """
        Continua uma conversa de vários turnos.

        `mensagens` é uma lista de {"role": "user" | "assistant", "content": str}.
        `instrucao_sistema` define o papel e as regras do assistente.
        """
        historico = [{"role": "system", "content": instrucao_sistema}]
        historico += [{"role": m["role"], "content": m["content"]} for m in mensagens]
        return self._gerar(historico)
