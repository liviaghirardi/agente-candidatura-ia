import os
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

# Carrega as variáveis do arquivo .env
load_dotenv()

# Tempo máximo (em segundos) de cada requisição à API
TIMEOUT_SEGUNDOS = int(os.getenv("GEMINI_TIMEOUT", "60"))

# Códigos de erro em que vale a pena tentar outro modelo
CODIGOS_TENTAR_PROXIMO = (404, 429, 500, 502, 503, 504)


def _limpar_chave(chave: str | None) -> str | None:
    """Remove espaços, quebras de linha e aspas que costumam vir ao copiar/colar a chave."""
    if not chave:
        return None
    chave = str(chave).strip().strip('"').strip("'").strip()
    return chave or None


def _chave_do_servidor() -> str | None:
    """Procura a chave no ambiente/.env e, se não houver, nos secrets do Streamlit."""
    chave = _limpar_chave(os.getenv("GEMINI_API_KEY"))
    if chave:
        return chave
    try:
        import streamlit as st

        return _limpar_chave(st.secrets.get("GEMINI_API_KEY"))
    except Exception:
        # Sem streamlit, sem secrets.toml ou fora de um app Streamlit
        return None


def _erro_de_chave(e: errors.APIError) -> bool:
    """Indica se o erro da API é de chave inválida, expirada ou sem permissão."""
    texto = str(e)
    return (
        "API_KEY_INVALID" in texto
        or "API key not valid" in texto
        or "API key expired" in texto
        or e.code in (401, 403)
    )


class GeminiClient:
    def __init__(self, api_key: str | None = None):
        # Uma chave informada pelo usuário na interface tem prioridade sobre a do .env
        chave_usuario = _limpar_chave(api_key)
        self.origem_chave = "barra lateral" if chave_usuario else "servidor"
        self.api_key = chave_usuario or _chave_do_servidor()
        self.model_name = os.getenv("MODELO_GEMINI", "gemini-3.8-flash")
        # Modelos alternativos (separados por vírgula) usados se o principal estiver indisponível
        self.modelos_reserva = [
            m.strip()
            for m in os.getenv(
                "MODELOS_GEMINI_RESERVA",
                "gemini-3.7-flash,gemini-3.5-flash-lite,gemini-3.1-flash-lite",
            ).split(",")
            if m.strip() and m.strip() != self.model_name
        ]

        if not self.api_key:
            raise ValueError(
                "Nenhuma chave do Gemini foi configurada. Informe a sua chave na barra lateral "
                "ou defina GEMINI_API_KEY no arquivo .env (ou nos secrets do Streamlit)."
            )

        # Inicializa o cliente com timeout e número limitado de tentativas,
        # para não ficar travado quando a API estiver sobrecarregada (erro 503).
        self.client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(
                timeout=TIMEOUT_SEGUNDOS * 1000,  # o SDK espera milissegundos
                retry_options=types.HttpRetryOptions(
                    attempts=3,
                    initial_delay=2.0,
                    max_delay=10.0,
                    http_status_codes=[429, 500, 502, 503, 504],
                ),
            ),
        )

    def _gerar(self, contents, config: types.GenerateContentConfig | None = None) -> str:
        """Chama o modelo principal e, se ele estiver indisponível, os modelos reserva."""
        ultimo_erro = None
        for modelo in [self.model_name, *self.modelos_reserva]:
            try:
                response = self.client.models.generate_content(
                    model=modelo,
                    contents=contents,
                    config=config,
                )
                return response.text or ""
            except errors.APIError as e:
                ultimo_erro = e
                if _erro_de_chave(e):
                    # Trocar de modelo não resolve: a chave é a mesma para todos
                    raise RuntimeError(self._mensagem_chave_invalida(e)) from e
                if e.code in CODIGOS_TENTAR_PROXIMO:
                    print(f"[GeminiClient] Modelo '{modelo}' indisponível ({e.code}). Tentando o próximo...")
                    continue
                raise RuntimeError(f"Erro ao comunicar com a API do Gemini: {e}") from e
            except Exception as e:
                ultimo_erro = e
                print(f"[GeminiClient] Falha com o modelo '{modelo}': {e}. Tentando o próximo...")
                continue

        raise RuntimeError(
            "Nenhum modelo do Gemini respondeu. A API pode estar sobrecarregada; "
            f"tente novamente em alguns minutos. Último erro: {ultimo_erro}"
        )

    def _mensagem_chave_invalida(self, e: errors.APIError) -> str:
        if self.origem_chave == "barra lateral":
            onde = "A chave digitada na barra lateral"
            dica = "Confira se copiou a chave inteira ou apague o campo para usar a chave do servidor."
        else:
            onde = "A chave GEMINI_API_KEY configurada no servidor (.env ou secrets do Streamlit)"
            dica = "Gere uma nova chave em aistudio.google.com/apikey e atualize a configuração."
        return f"{onde} foi recusada pelo Google (erro {e.code}: chave inválida, expirada ou sem permissão). {dica}"

    def gerar_resposta(self, prompt: str) -> str:
        """Envia um prompt único e devolve o texto da resposta."""
        return self._gerar(prompt)

    def conversar(self, mensagens: list[dict], instrucao_sistema: str) -> str:
        """
        Continua uma conversa de vários turnos.

        `mensagens` é uma lista de {"role": "user" | "assistant", "content": str}.
        `instrucao_sistema` define o papel e as regras do assistente.
        """
        contents = [
            types.Content(
                role="model" if m["role"] == "assistant" else "user",
                parts=[types.Part(text=m["content"])],
            )
            for m in mensagens
        ]
        config = types.GenerateContentConfig(system_instruction=instrucao_sistema)
        return self._gerar(contents, config)
