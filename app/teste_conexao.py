from app.groq_client import GroqClient

try:
    print("Conectando ao Groq...")
    ia = GroqClient()
    resposta = ia.gerar_resposta("Responda apenas com: 'Conexão estabelecida com sucesso!'")
    print(resposta.strip())
except Exception as e:
    print(f"Erro no teste: {e}")
