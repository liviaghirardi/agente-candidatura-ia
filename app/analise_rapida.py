"""Análise rápida: extrai os dados da vaga e estima o match com o currículo."""

import streamlit as st

from app.adaptador_curriculo import AdaptadorCurriculo
from app.analisador_vaga import AnalisadorVaga


def executar(curriculo: str, vaga: str) -> dict:
    """Roda a análise da vaga e a adaptação do currículo."""
    analise_vaga = AnalisadorVaga().analisar(vaga)
    adaptacao = AdaptadorCurriculo().adaptar({"curriculo": curriculo}, analise_vaga)
    return {"vaga": analise_vaga, "adaptacao": adaptacao}


def _lista_md(itens: list) -> str:
    return "\n".join(f"- {i}" for i in itens) or "- (nenhum)"


def em_markdown(dados: dict) -> str:
    """Versão em texto do resultado, usada no download e como contexto para o chat."""
    vaga, adaptacao = dados["vaga"], dados["adaptacao"]
    return (
        "# Análise rápida\n\n"
        f"**Match com a vaga:** {adaptacao.get('match_score_estimado', 'N/A')}\n\n"
        f"## Resumo profissional personalizado\n{adaptacao.get('resumo_personalizado', '')}\n\n"
        f"## Pontos fortes alinhados\n{_lista_md(adaptacao.get('pontos_fortes', []))}\n\n"
        f"## Recomendações de melhoria\n{_lista_md(adaptacao.get('recomendacoes_melhoria', []))}\n\n"
        f"## A vaga\n**Cargo:** {vaga.get('cargo', 'N/A')}  \n**Nível:** {vaga.get('nivel', 'N/A')}\n\n"
        f"**Requisitos obrigatórios:**\n{_lista_md(vaga.get('requisitos_obrigatorios', []))}\n\n"
        f"**Diferenciais:**\n{_lista_md(vaga.get('diferenciais', []))}\n\n"
        f"## Palavras-chave para ATS\n{', '.join(vaga.get('palavras_chave', [])) or '(nenhuma)'}\n"
    )


def exibir(dados: dict) -> None:
    """Mostra o resultado em abas."""
    vaga, adaptacao = dados["vaga"], dados["adaptacao"]
    aba1, aba2, aba3 = st.tabs(["Adaptação e match", "Análise da vaga", "Palavras-chave ATS"])

    with aba1:
        st.metric("Match com a vaga", adaptacao.get("match_score_estimado", "N/A"), border=True)
        st.markdown("**Resumo profissional personalizado**")
        st.info(adaptacao.get("resumo_personalizado", ""))
        st.markdown("**Pontos fortes alinhados**")
        st.markdown(_lista_md(adaptacao.get("pontos_fortes", [])))
        st.markdown("**Recomendações de melhoria**")
        st.markdown(_lista_md(adaptacao.get("recomendacoes_melhoria", [])))

    with aba2:
        st.markdown(f"**Cargo:** {vaga.get('cargo', 'N/A')}  \n**Nível:** {vaga.get('nivel', 'N/A')}")
        st.markdown("**Requisitos obrigatórios**")
        st.markdown(_lista_md(vaga.get("requisitos_obrigatorios", [])))
        st.markdown("**Diferenciais**")
        st.markdown(_lista_md(vaga.get("diferenciais", [])))

    with aba3:
        palavras = vaga.get("palavras_chave", [])
        if palavras:
            st.caption("Inclua termos como estes no currículo para passar pelos filtros automáticos:")
            st.code(", ".join(palavras), language=None, wrap_lines=True)
        else:
            st.caption("Nenhuma palavra-chave destacada.")
