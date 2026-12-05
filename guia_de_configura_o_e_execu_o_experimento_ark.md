# Guia de Configuração e Execução — Experimento Ark (UFOP / LECoMP)

Bem-vindo(a) ao laboratório prático de Engenharia de Software! Este guia vai te ajudar, passo a passo, a baixar o projeto, configurar o ambiente Python, gerar sua chave gratuita da API do Google Gemini e executar o agente didático **Ark** para o experimento.

> **Importante:** Este tutorial funciona tanto para **Windows** quanto para **Ubuntu (Linux)**. Basta seguir os comandos marcados com o seu sistema operacional.

---

## 1. O que você precisa ter instalado antes de começar

Antes de rodar o projeto, verifique se você tem dois programas instalados no computador:

1. **Git** (para baixar o código do projeto):
   - **Windows:** Baixe em [git-scm.com/downloads](https://git-scm.com/downloads) e instale clicando em *Next* até concluir.
   - **Ubuntu:** Abra o terminal e rode:
     ```bash
     sudo apt update && sudo apt install -y git
     ```
2. **Python 3.11 ou superior** (versão mínima exigida pelo Ark):
   - **Windows:** Baixe em [python.org/downloads](https://www.python.org/downloads/). **Atenção:** na primeira tela do instalador, marque obrigatoriamente a caixinha **"Add python.exe to PATH"** antes de clicar em *Install Now*.
   - **Ubuntu:** Verifique se já possui Python 3.11+ e o módulo `venv` rodando:
     ```bash
     python3 --version
     sudo apt install -y python3-venv python3-pip
     ```

Para confirmar que tudo está pronto, abra o terminal (**PowerShell** no Windows ou **Terminal** no Ubuntu) e teste:

```bash
git --version
python --version   # No Ubuntu, use: python3 --version
```

---

## 2. Baixar o projeto (Clonar o repositório)

No terminal, navegue até a pasta onde deseja salvar o projeto (por exemplo, `Documentos` ou `Desktop`) e execute:

```bash
git clone https://github.com/adonisoliveiradasilva/ark.git
cd ark
```

Você agora está dentro da pasta raiz do projeto `ark`. **Mantenha esse terminal aberto** para os próximos passos.

---

## 3. Criar e ativar o ambiente virtual (`venv`)

O ambiente virtual isola as bibliotecas deste projeto para não bagunçar o Python do seu computador.

### No Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> **Deu erro de permissão (texto vermelho sobre `ExecutionPolicy`)?**
> Rode o comando abaixo uma única vez e depois tente ativar o `.venv` novamente:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### No Ubuntu (Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Como saber se deu certo?** O texto `(.venv)` vai aparecer no começo da linha do seu terminal.

---

## 4. Instalar as dependências do projeto

Com o `(.venv)` ativo no terminal, instale as bibliotecas necessárias:

```bash
pip install -r requirements.txt
```

---

## 5. Gerar sua chave gratuita da API (Google AI Studio)

O agente Ark precisa se conectar a um modelo de IA (Google Gemini). Cada estudante deve gerar e usar a **própria chave** gratuita:

1. Acesse [aistudio.google.com](https://aistudio.google.com/) e faça login com sua conta Google.
2. No menu lateral esquerdo, clique em **Get API key** (ou **Chaves de API**).
3. Clique no botão **Create API key** (Criar chave de API).
4. Selecione um projeto (ou crie um novo projeto padrão) e copie a chave gerada (ela começa com `AIza...`).

> **Dica:** Não compartilhe sua chave com colegas — o Google aplica limites de requisições por chave.

---

## 6. Configurar a chave da API no terminal

O Ark lê a chave diretamente de uma variável de ambiente chamada `OPENAI_API_KEY` na sessão atual do terminal (ele **não** lê arquivos `.env` automaticamente).

Substitua `SUA_CHAVE_AQUI` pela chave copiada no Passo 5 e execute:

### No Windows (PowerShell)

```powershell
$env:OPENAI_API_KEY="SUA_CHAVE_AQUI"
```

### No Ubuntu (Linux)

```bash
export OPENAI_API_KEY="SUA_CHAVE_AQUI"
```

> **Atenção:** Se você fechar o terminal e abrir outro, precisará rodar esse comando novamente antes de executar o Ark.

*(O arquivo `config/config.json` já vem pré-configurado para o modelo `gemini-3.5-flash` via endpoint compatível da Google. Não é necessário editá-lo.)*

---

## 7. Entendendo o seu desafio no experimento

1. **Observe o Diagrama de Classes UML** exibido nos slides da apresentação. Ele define a arquitetura correta das três classes do sistema: `Pedido`, `ItemPedido` e `Produto`.
2. **Explore a pasta do problema:** abra a pasta `test_workspace/uml_001_refactoring/` no seu editor de código (como o VS Code):
   - `src/produto.py`, `src/item_pedido.py` e `src/pedido.py`: código Python atual (contém violações arquiteturais, de nomenclatura e de responsabilidade em relação ao Diagrama UML).
   - `tests/test_domain.py`: testes unitários que hoje estão falhando e validam a arquitetura correta (**não edite este arquivo**).
   - `prompt.txt`: **este é o arquivo que você vai editar!**
3. **Escreva suas instruções:** abra o arquivo `test_workspace/uml_001_refactoring/prompt.txt`, apague o texto `COLOCAR O PROMPT AQUI` e escreva o seu prompt orientando o agente Ark a resolver o problema de refatoração, seguindo exatamente as orientações passadas para o seu grupo. Salve o arquivo (`Ctrl+S`).

---

## 8. Executar o agente Ark e aprovar as edições

No terminal (com o `(.venv)` ativo e a variável `OPENAI_API_KEY` configurada), execute a partir da raiz da pasta `ark`:

```bash
python run_ark.py ./test_workspace/uml_001_refactoring
```

### Como funciona a execução no terminal

- O Ark cria uma cópia isolada do problema na pasta `ark-workspace/` (seus arquivos originais em `test_workspace/` ficam protegidos). Caso queira inspecionar o código final refatorado após a execução, ele estará em **`ark-workspace/src/`**.
- Ele lê o seu `prompt.txt` e começa a trabalhar automaticamente (lendo arquivos, propondo edições e rodando testes).
- **Sua interação obrigatória:** sempre que o agente quiser alterar um arquivo, ele mostrará as diferenças (*diff*) na tela e perguntará:
  ```text
  Authorize edit? [y/N]:
  ```
  - Digite **`y`** e aperte `Enter` para **aprovar** a alteração.
  - Digite **`n`** (ou apenas aperte `Enter`) para **rejeitar** a alteração e fazer o agente tentar outra abordagem.
- O agente encerra sozinho quando consegue passar nos testes e chama `finish` (ou após o limite máximo de 20 iterações). Se precisar interromper manualmente a qualquer momento, pressione `Ctrl+C`.

---

## 9. Coletar o log e enviar no Formulário

Ao terminar a execução do Ark:

1. **Atenção ao arquivo de log:** o Ark gera um arquivo chamado **`agent_trace.log`** na raiz da pasta `ark/`.
   > **CUIDADO:** toda vez que você roda o `run_ark.py` novamente, o arquivo `agent_trace.log` é **apagado e sobrescrito**! Se for fazer mais de uma tentativa, faça uma cópia do arquivo antes de rodar de novo.
2. Abra o arquivo `agent_trace.log`, selecione **todo o conteúdo** (`Ctrl+A`) e copie (`Ctrl+C`).
3. Acesse o **Formulário de Avaliação** do experimento:
   - [Abrir Formulário no Google Forms](https://docs.google.com/forms/d/e/1FAIpQLSdF0mZvuluX_eT-zBBbtPilOTSC8b0DiwH1zRaTonD46kG2Lw/viewform?usp=publish-editor)
4. Cole o conteúdo do `agent_trace.log` no campo indicado e responda às perguntas sobre a sua experiência.

---

### Solução rápida de problemas comuns

| Problema | Como resolver |
| :--- | :--- |
| `No module named 'pytest_mock'` ou erro na fixture `mocker` | Rode `pip install pytest-mock` com o `(.venv)` ativo. |
| Erro de autenticação (`401` / `403` / API Key inválida) | Verifique se rodou o comando do Passo 6 no **mesmo terminal** em que executou o `run_ark.py`. |
| Erro `429` (Limite de requisições) | Aguarde cerca de 30 a 60 segundos e execute novamente. |
| `python` não reconhecido no Ubuntu | Use `python3` no lugar de `python` ao criar o `venv`. Após ativar o `(.venv)`, `python` funcionará normalmente. |