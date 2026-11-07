# Para GROQ
# import os
# import urllib.request
# import json

# api_key = os.environ.get("OPENAI_API_KEY")
# req = urllib.request.Request(
#     "https://api.groq.com/openai/v1/models",
#     headers={
#         "Authorization": f"Bearer {api_key}",
#         "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
#     }
# )

# try:
#     with urllib.request.urlopen(req) as response:
#         dados = json.loads(response.read().decode())
#         modelos = [m["id"] for m in dados["data"]]
        
#         print("Modelos liberados para a sua chave no Groq:")
#         for m in sorted(modelos):
#             print(f"- {m}")
# except Exception as e:
#     print(f"Erro ao consultar a API: {e}")

# Para Google Gemini
import os
import requests

# Pega a chave que está configurada no seu terminal
api_key = os.environ.get("OPENAI_API_KEY")

if not api_key:
    print("ERRO: A variável OPENAI_API_KEY não está configurada no terminal.")
    exit()

# Bate exatamente no endpoint de compatibilidade da OpenAI do Google
url = "https://generativelanguage.googleapis.com/v1beta/openai/models"
headers = {"Authorization": f"Bearer {api_key}"}

print("Consultando a API do Google... Aguarde.\n")
response = requests.get(url, headers=headers)

if response.status_code == 200:
    models = response.json().get('data', [])
    print("SUCESSO! Sua chave é válida. Aqui estão os modelos que você pode usar no config.json:\n")
    for model in models:
        print(f" - {model['id']}")
else:
    print(f"FALHA! Erro {response.status_code}")
    print(f"Detalhes: {response.text}")