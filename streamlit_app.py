import streamlit as st

from app import assistente_chat as chat

st.set_page_config(
    page_title="Agente de Candidatura IA",
    page_icon=":material/work:",
    layout="centered",
)

# O toggle do perfil salvo começa ligado quando existe app/perfil.json
st.session_state.setdefault("conversa", None)
st.session_state.setdefault("cv_usar_perfil", chat.tem_perfil_local())

# Atalhos redondos, no estilo dos favoritos do Google
st.html(
    """
    <style>
    [class*="st-key-atalho_"] button {
        width: 2.75rem;
        height: 2.75rem;
        border-radius: 50%;
        border: none;
        background: rgba(128, 128, 128, 0.16);
        font-size: 1.15rem;
    }
    [class*="st-key-atalho_"] button:hover {
        background: rgba(128, 128, 128, 0.28);
    }
    </style>
    """
)

def logo(nivel: str = "#") -> str:
    return f"{nivel} Candidatura IA"


def blocos_curriculo_e_vaga() -> None:
    """Os dois blocos de entrada. Ficam sempre na tela para não perder o que foi preenchido."""
    # Lado a lado no computador; no celular (até 640px) as colunas empilham sozinhas.
    # Sem altura fixa, para não criar uma rolagem dentro da página no celular.
    col_cv, col_vaga = st.columns(2)
    with col_cv.container(border=True):
        st.markdown("**:material/description: Seu currículo**")
        if chat.tem_perfil_local():
            st.toggle("Usar meu perfil salvo", key="cv_usar_perfil")
        st.file_uploader("Currículo em PDF", type=["pdf"], key="cv_pdf", label_visibility="collapsed")
        st.text_area(
            "Texto do currículo",
            key="cv_texto",
            height=90,
            placeholder="Ou cole aqui o texto do currículo...",
            label_visibility="collapsed",
        )
    with col_vaga.container(border=True):
        st.markdown("**:material/work: A vaga**")
        st.text_area(
            "Descrição da vaga",
            key="vaga_texto",
            height=220,
            placeholder="Cole aqui a descrição da vaga...",
            label_visibility="collapsed",
        )


erro = st.session_state.pop("erro_ia", None)

if chat.conversa() is None:
    # ------------------------------------------------------------ página inicial
    st.space("large")
    st.markdown(logo("#"), text_alignment="center")
    st.caption("Seu agente de candidatura: peça o que precisar sobre a vaga e o seu currículo.", text_alignment="center")

    pedido = st.chat_input(
        "Peça o que precisar sobre a vaga ou o currículo",
        key="chat_inicio",
    )
    avisos = st.empty()
    if erro:
        avisos.error(erro, title="Não foi possível responder agora")

    blocos_curriculo_e_vaga()

    # Grade responsiva: 4 atalhos por linha no computador e 2x2 no celular,
    # pois cada coluna precisa de pelo menos 140px para o nome caber.
    st.space("small")
    clicado = None
    grade = st.grid(len(chat.ATALHOS), min_column_width=140, gap="small")
    for chave, atalho in chat.ATALHOS.items():
        with grade.container(horizontal_alignment="center", gap="small"):
            if st.button(atalho["icone"], key=f"atalho_{chave}", help=atalho["ajuda"]):
                clicado = chave
            st.caption(atalho["titulo"], text_alignment="center")

    st.space("medium")
    st.caption(
        ":material/verified_user: A IA nunca inventa experiências: tudo que entra no currículo vem do "
        "seu currículo ou das suas respostas.",
        text_alignment="center",
    )

    aviso = None
    if pedido:
        aviso = chat.iniciar("geral", pedido)
    elif clicado:
        aviso = chat.iniciar(clicado, chat.ATALHOS[clicado]["pedido"])
    if pedido or clicado:
        if aviso:
            avisos.warning(aviso, title="Falta uma informação")
        else:
            st.rerun()
else:
    # ------------------------------------------------------------ conversa
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(logo("###"), width="content")
        st.space("stretch")
        ultima = chat.ultima_resposta()
        st.download_button(
            "Baixar",
            data=ultima or "",
            file_name="resposta.md",
            mime="text/markdown",
            icon=":material/download:",
            disabled=ultima is None,
            key="baixar_resposta",
        )
        st.button("Nova conversa", icon=":material/add:", on_click=chat.encerrar, key="nova_conversa")

    with st.expander("Currículo e vaga", icon=":material/description:"):
        blocos_curriculo_e_vaga()

    if erro:
        st.error(erro, title="Não foi possível responder agora")

    prompt = st.chat_input("Responda ou peça algo...", key="chat_conversa", submit_mode="disable")
    if prompt:
        chat.enviar(prompt)

    chat.exibir_mensagens()
    chat.responder_pendente()
