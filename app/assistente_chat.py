"""Lógica da conversa: contexto (currículo e vaga), modos/atalhos e geração das respostas."""

import json
from pathlib import Path

import streamlit as st
from pypdf import PdfReader

from app import analise_rapida
from app.ia_client import criar_cliente

RAIZ = Path(__file__).resolve().parent.parent
PASTA_PROMPTS = RAIZ / "prompts"
PERFIL_PATH = RAIZ / "app" / "perfil.json"

# Prompt usado no chat livre (e nas perguntas que seguem uma análise rápida)
PROMPT_GERAL = "assistente_geral"

# Atalhos da página inicial. "pedido" é o que aparece no chat como mensagem da pessoa.
ATALHOS = {
    "compatibilidade": {
        "titulo": "Compatibilidade",
        "icone": ":material/fact_check:",
        "ajuda": "Avalia o currículo para a vaga, pergunta sobre as lacunas e monta um currículo otimizado.",
        "prompt": "compatibilidade_curriculo",
        "pedido": "Analise a compatibilidade do meu currículo com esta vaga.",
    },
    "entrevista": {
        "titulo": "Roteiro de entrevista",
        "icone": ":material/record_voice_over:",
        "ajuda": "Monta um roteiro de entrevista com base na vaga e nas suas experiências.",
        "prompt": "roteiro_entrevista",
        "pedido": "Monte um roteiro de entrevista para esta vaga.",
    },
    "simulacao": {
        "titulo": "Simular entrevista",
        "icone": ":material/mic:",
        "ajuda": "A IA faz o papel do entrevistador, uma pergunta por vez, e dá feedback.",
        "prompt": "roteiro_entrevista",
        "pedido": "Quero fazer uma simulação de entrevista para esta vaga. Pule o roteiro e comece com a primeira pergunta.",
    },
    "rapida": {
        "titulo": "Análise rápida",
        "icone": ":material/bolt:",
        "ajuda": "Extrai requisitos e palavras-chave da vaga e estima o match com seu perfil.",
        "prompt": PROMPT_GERAL,
        "pedido": "Faça uma análise rápida da vaga e do meu currículo.",
    },
}


def regras_honestidade() -> str:
    """Regras de honestidade comuns a todos os prompts (prompts/regras_honestidade.md)."""
    return (PASTA_PROMPTS / "regras_honestidade.md").read_text(encoding="utf-8")


def carregar_prompt(nome: str) -> str:
    """Lê um prompt de sistema da pasta `prompts/` e acrescenta as regras de honestidade no final."""
    prompt = (PASTA_PROMPTS / f"{nome}.md").read_text(encoding="utf-8")
    return f"{prompt.rstrip()}\n\n{regras_honestidade()}"


def ler_pdf(arquivo) -> str:
    """Extrai o texto de um PDF enviado pelo usuário."""
    leitor = PdfReader(arquivo)
    return "\n".join((pagina.extract_text() or "") for pagina in leitor.pages).strip()


def perfil_local_em_texto() -> str | None:
    """Devolve o perfil salvo em `app/perfil.json` (se existir) como texto JSON."""
    if not PERFIL_PATH.exists():
        return None
    with open(PERFIL_PATH, encoding="utf-8") as f:
        return json.dumps(json.load(f), ensure_ascii=False, indent=2)


def tem_perfil_local() -> bool:
    return PERFIL_PATH.exists()


def cliente_ia():
    """Cria o cliente de IA usando a chave configurada no servidor."""
    return criar_cliente()


# ---------------------------------------------------------------- contexto
def curriculo_atual() -> str:
    """Escolhe a fonte do currículo nos blocos da página: texto colado > PDF > perfil salvo."""
    texto = st.session_state.get("cv_texto", "") or ""
    if texto.strip():
        return texto.strip()
    arquivo = st.session_state.get("cv_pdf")
    if arquivo is not None:
        arquivo.seek(0)
        return ler_pdf(arquivo)
    if st.session_state.get("cv_usar_perfil"):
        return perfil_local_em_texto() or ""
    return ""


def vaga_atual() -> str:
    return (st.session_state.get("vaga_texto", "") or "").strip()


def montar_mensagem_inicial(curriculo: str, vaga: str, pedido: str) -> str:
    partes = []
    if curriculo:
        partes.append(f"MEU CURRÍCULO:\n{curriculo}")
    if vaga:
        partes.append(f"A VAGA:\n{vaga}")
    partes.append(f"PEDIDO:\n{pedido}")
    return "\n\n".join(partes)


# ---------------------------------------------------------------- conversa
def conversa() -> dict | None:
    """A conversa atual: {"modo": str, "mensagens": [...]} ou None na página inicial."""
    return st.session_state.get("conversa")


def iniciar(modo: str, pedido: str) -> str | None:
    """
    Começa uma conversa no modo indicado ("geral" ou a chave de um atalho).
    Devolve uma mensagem de aviso se faltar algo; senão, None.
    """
    curriculo = curriculo_atual()
    vaga = vaga_atual()
    if modo != "geral":
        if not curriculo:
            return "Adicione seu currículo (PDF ou texto) no bloco **Seu currículo**."
        if not vaga:
            return "Cole a descrição da vaga no bloco **A vaga**."

    st.session_state["conversa"] = {
        "modo": modo,
        "curriculo": curriculo,
        "vaga": vaga,
        "mensagens": [
            {
                "role": "user",
                "content": montar_mensagem_inicial(curriculo, vaga, pedido),
                "exibir": pedido,
            }
        ],
    }
    return None


def encerrar() -> None:
    st.session_state["conversa"] = None


def _prompt_do_modo(modo: str) -> str:
    return ATALHOS[modo]["prompt"] if modo in ATALHOS else PROMPT_GERAL


def responder_pendente() -> None:
    """Se a última mensagem é da pessoa, gera a resposta da IA (com spinner) e salva."""
    dados = conversa()
    if not dados or dados["mensagens"][-1]["role"] != "user":
        return
    mensagens = dados["mensagens"]

    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            try:
                if dados["modo"] == "rapida" and len(mensagens) == 1:
                    resultado = analise_rapida.executar(dados["curriculo"], dados["vaga"])
                    resposta = {
                        "role": "assistant",
                        "content": analise_rapida.em_markdown(resultado),
                        "tipo": "rapida",
                        "dados": resultado,
                    }
                else:
                    texto = cliente_ia().conversar(mensagens, carregar_prompt(_prompt_do_modo(dados["modo"])))
                    resposta = {"role": "assistant", "content": texto}
            except Exception as e:
                mensagens.pop()  # descarta a mensagem para a pessoa poder reenviar
                if not mensagens:
                    encerrar()
                st.session_state["erro_ia"] = str(e)
                st.rerun()

    mensagens.append(resposta)
    st.rerun()  # redesenha a conversa já com a nova resposta


def exibir_mensagens() -> None:
    for msg in conversa()["mensagens"]:
        with st.chat_message(msg["role"]):
            if msg.get("tipo") == "rapida":
                analise_rapida.exibir(msg["dados"])
            else:
                st.markdown(msg.get("exibir", msg["content"]))


def enviar(texto: str) -> None:
    """Adiciona uma nova mensagem da pessoa à conversa atual."""
    conversa()["mensagens"].append({"role": "user", "content": texto})


def ultima_resposta() -> str | None:
    dados = conversa()
    if not dados:
        return None
    respostas = [m for m in dados["mensagens"] if m["role"] == "assistant"]
    return respostas[-1]["content"] if respostas else None
