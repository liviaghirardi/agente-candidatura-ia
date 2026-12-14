from app.ia_client import criar_cliente, provedor_atual

try:
    print(f"Conectando ao provedor de IA: {provedor_atual()}...")
    ia = criar_cliente()
    resposta = ia.gerar_resposta("Responda apenas com: 'Conexão estabelecida com sucesso!'")
    print(resposta.strip())
except Exception as e:
    print(f"Erro no teste: {e}")
