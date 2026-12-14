# Agente de Candidatura IA

Assistente com inteligência artificial que ajuda você a se candidatar a uma vaga: avalia seu currículo para a vaga, encontra o que está faltando, monta um currículo otimizado e prepara você para a entrevista, **sem inventar nada sobre você**.

**[Acesse o app](https://agentedecanditaturas.streamlit.app/)**

---

## Como usar

1. Envie seu currículo (PDF ou texto colado) no bloco **Seu currículo**.
2. Cole a descrição da vaga no bloco **A vaga**.
3. Escolha uma funcionalidade nos atalhos ou peça o que precisar no chat.

A tela inicial segue o estilo do Google: um chat no topo, os dois blocos no meio e os atalhos embaixo. A interface também se adapta ao celular.

## Funcionalidades

| Atalho | O que faz |
|---|---|
| **Compatibilidade** | Uma "banca" de avaliadores (filtro automático ATS, gestor da vaga, recrutador, colega de time e concorrente) tenta reprovar o currículo. Em seguida, a IA pergunta sobre cada lacuna (se você tem a habilidade e onde a adquiriu) e só então monta o currículo otimizado. |
| **Roteiro de entrevista** | Monta um roteiro com a leitura da vaga e da cultura da empresa, o pitch "fale sobre você", as perguntas prováveis com respostas no método STAR e perguntas para você fazer ao entrevistador. |
| **Simular entrevista** | A IA faz o papel do entrevistador: faz uma pergunta por vez, dá feedback sobre cada resposta e, no final, faz uma avaliação geral. |
| **Análise rápida** | Extrai cargo, nível, requisitos, diferenciais e palavras-chave para ATS, e estima o match do currículo com a vaga. |
| **Chat livre** | Para qualquer outro pedido: carta de apresentação, mensagem para recrutador, resumo do LinkedIn, dúvidas de carreira etc. |

Depois de cada resposta, você pode continuar a conversa e baixar a última resposta em Markdown.

## Compromisso com a honestidade

O agente foi feito para **melhorar a forma como você apresenta o que já tem, nunca para inventar**:

- Tudo o que a IA escreve sobre você precisa ter vindo do seu currículo ou das suas respostas na conversa.
- Estudar uma tecnologia não vira "experiência" com ela, e o que a vaga pede e o currículo não mostra continua sendo uma lacuna.
- Quando falta uma informação, a IA pergunta ou deixa um marcador `[PREENCHER: ...]` em vez de chutar.

Essas regras ficam em [`prompts/regras_honestidade.md`](prompts/regras_honestidade.md) e são anexadas automaticamente a todos os prompts. Além disso, a IA roda com temperatura baixa, o que reduz respostas "criativas".

## Tecnologias

- **[Streamlit](https://streamlit.io/)**: interface web e deploy no Streamlit Community Cloud.
- **[Groq](https://groq.com/)**: provedor de IA padrão (plano gratuito). Usa os modelos `openai/gpt-oss-120b`, `qwen/qwen3.8-27b` e `openai/gpt-oss-20b`, com troca automática para outro modelo quando um falha.
- **pypdf**: leitura do currículo em PDF.
- **python-dotenv**: leitura das configurações do arquivo `.env`.

## Como funciona

```mermaid
graph TD
    A[Usuário] -->|Currículo + vaga + pedido| B[Interface Streamlit]
    B -->|Atalho ou chat| C[Assistente de conversa]
    C -->|Prompt do modo + regras de honestidade| D[Cliente Groq]
    C -->|Análise rápida| G[Analisador de vaga + Adaptador de currículo]
    G --> D
    D -->|Modelo principal ou reserva| E[API do Groq]
    E -->|Resposta| B
```

Cada atalho usa um prompt próprio da pasta [`prompts/`](prompts/). O chat livre usa o [`assistente_geral.md`](prompts/assistente_geral.md).

## Rodando localmente

Pré-requisitos: Python 3.10 ou superior e uma chave gratuita do Groq, criada em [console.groq.com/keys](https://console.groq.com/keys).

```bash
git clone https://github.com/liviaghirardi/agente-candidatura-ia.git
cd agente-candidatura-ia

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copie o `.env.example` para `.env` e preencha a sua chave:

```env
GROQ_API_KEY=sua_chave_aqui
```

Teste a conexão com a IA e rode o app:

```bash
python -m app.teste_conexao
streamlit run streamlit_app.py
```

O app abre em `http://localhost:8501`.

### Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `GROQ_API_KEY` | (obrigatória) | Chave da API do Groq. |
| `MODELO_GROQ` | `openai/gpt-oss-120b` | Modelo principal. |
| `MODELOS_GROQ_RESERVA` | `qwen/qwen3.8-27b,openai/gpt-oss-20b` | Modelos usados se o principal falhar. |
| `GROQ_TEMPERATURA` | `0.3` | Quanto mais baixa, mais fiel aos fatos. |
| `GROQ_TIMEOUT` | `60` | Tempo máximo de cada requisição, em segundos. |

## Deploy

O app está publicado no **Streamlit Community Cloud**. A chave da IA **não fica no código**: ela é configurada em *Settings → Secrets* do app:

```toml
GROQ_API_KEY = "sua_chave"
```

Assim, quem usa o app não precisa informar nenhuma chave.

## Estrutura do projeto

```
├── streamlit_app.py          # Interface (página inicial e conversa)
├── .streamlit/config.toml    # Tema (escuro, estilo Google)
├── app/
│   ├── assistente_chat.py    # Conversa, atalhos e contexto (currículo e vaga)
│   ├── analise_rapida.py     # Análise rápida (execução e exibição)
│   ├── analisador_vaga.py    # Extrai requisitos e palavras-chave da vaga
│   ├── adaptador_curriculo.py  # Cruza currículo e vaga e estima o match
│   ├── groq_client.py        # Cliente do Groq com modelos reserva
│   └── teste_conexao.py      # Teste rápido de conexão com a IA
├── prompts/                  # Prompts de cada funcionalidade + regras de honestidade
└── requirements.txt
```

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).
