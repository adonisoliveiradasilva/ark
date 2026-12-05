<!--
Estrutura esperada de arquivos na mesma pasta:
.
├── apresentacao_ic_ufop.md
└── imagens/
    ├── logo-ufop.png
    ├── logo-lecomp.png
    ├── logo-ark.png
    └── modelo-quasi-experimento.png
-->

<!-- Slide 1: Capa -->

<p align="center">
  <img src="imagens/logo-ufop.png" alt="Logo UFOP" height="90" />
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="imagens/logo-lecomp.png" alt="Logo LECoMP" height="90" />
</p>

# Reimaginando a Formação em Engenharia de Software na Era da Inteligência Artificial

**Autores:** Adonis Oliveira da Silva & Igor Muzetti Pereira  
**Curso / Instituição:** Sistemas de Informação — Universidade Federal de Ouro Preto (UFOP)  
**Laboratório:** LECoMP — Laboratório de Estudos em Computação do Médio Piracicaba

---

<!-- Slide 2: Objetivo -->

## Objetivo

> **Analisar** os métodos de colaboração humano-agente (orquestração SASE *vs.* interação livre/*vibe coding*)  
> **com a finalidade de** comparar a qualidade da refatoração de código  
> **com relação ao** esgotamento de recursos da API (tokens e iterações) e à fidelidade arquitetural  
> **do ponto de vista de** pesquisadores e estudantes de computação  
> **no contexto de** tarefas práticas de laboratório com o agente didático Ark em disciplinas de Engenharia de Software.

---

<!-- Slide 3: Agente ARK -->

## Agente ARK

<p align="center">
  <img src="imagens/logo-ark.png" alt="Logo Agente Ark" width="180" />
</p>

- **Foco Restrito:** Ferramenta acadêmica de propósito específico e didático.
- **Isolamento Transacional:** Preserva os arquivos originais no *workspace*.
- **Edições Controladas:** Exige aprovação humana unificada no terminal.
- **Trava de Segurança:** *Rollback* automático após 20 iterações.

---

<!-- Slide 4: Como vai funcionar o experimento -->

## Como vai funcionar o experimento

![Fluxo do Quasi-Experimento com o Agente Ark](imagens/modelo-quasi-experimento.png)

### Etapas do Fluxo Experimental

1. **Ponto de partida**
   - **Workspace Ark (`uml_001_refactoring`):** 3 classes Python com violações arquiteturais, de nomenclatura e de responsabilidade + script de testes falhando.
   - **Insumo físico:** Diagrama de Classes UML (PDF).
2. **A bifurcação**
   - **Grupo A (Controle — *Vibe Coding*):** Iteração irrestrita (uso do agente sem os métodos previstos) e foco reativo no erro do console (*"Conserta aí pra mim"*).
   - **Grupo B (Experimental — Orquestração SASE):** Métodos de orquestração (Sabatina / *Mission Brief*) e foco na descrição e tradução do diagrama UML.
3. **Execução no Ark (*Loop* Agêntico)**
   - Leitura (`read_file`) $\rightarrow$ Proposta de *Diff* (`edit_file [y/N]`) $\rightarrow$ Validação dos testes (`run_tests` / `finish`).
4. **Coleta e Análise**
   - **Dados quantitativos (logs):** `agent_trace.log` com total de tokens e iterações.
   - **Dados qualitativos (aluno):** Inspeção do *diff* (verificar se o resultado atende ao solicitado) e questionário (questões Likert e abertas).

---

<!-- Slide 5: Separação dos grupos -->

## Separação dos grupos A e B

> **Nota interna:** *Slide apenas para avaliação da forma de separar os grupos.*

- Dividir os alunos pela forma como estão dispostos na sala (por exemplo, lado esquerdo e lado direito).

---

<!-- Slide 6: Protocolo SASE -->

## Protocolo SASE

> **Restrição de apresentação:** *Slide apenas para o Grupo B.*

- **O *Mission Brief* (Tradução Arquitetural):** O diagrama UML é a única fonte da verdade. O seu primeiro *prompt* deve ser um manual de instruções definindo o vocabulário e os padrões de projeto exigidos.
- **Testes como Critério de Aceitação:** A digitação foi delegada, mas a validação é sua. Nunca aprove um *diff* (`[y/N]`) no terminal do Ark sem cruzar a proposta da IA com as restrições arquiteturais do seu *Mission Brief*.

---

<!-- Slide 7: Exemplo de Mission Brief -->

## Exemplo de *Mission Brief*

> **Restrição de apresentação:** *Slide apenas para o Grupo B.*

```text
[MISSION BRIEF - REFATORAÇÃO ARQUITETURAL UML]

Contexto:
As três classes em `src/` (`Produto`, `ItemPedido` e `Pedido`) estão violando o
Diagrama de Classes UML oficial, com atributos e métodos fora do padrão,
responsabilidades trocadas, herança indevida e quebra de encapsulamento.

Restrições Arquiteturais (Fonte da Verdade — UML):
1. PRODUTO (`src/produto.py`):
   - Deve possuir estritamente os atributos `id: int`, `nome: str` e `preco: float`
     no construtor `(self, id, nome, preco)`.
   - Remova atributos e métodos legados (`codigo`, `descricao`, `valor_unitario`,
     `quantidade` e `calcular_subtotal()`).

2. AGREGAÇÃO EM ITEMPEDIDO (`src/item_pedido.py`):
   - `ItemPedido` NÃO DEVE herdar de `Produto`.
   - Deve receber `produto` (instância de `Produto`) e `quantidade` no construtor,
     armazenando `self.produto` e `self.quantidade`.
   - Implemente `calcular_subtotal() -> float` retornando
     `float(self.produto.preco * self.quantidade)`.
   - Remova nomes legados (`qtd` e `obter_valor()`).

3. COMPOSIÇÃO E ENCAPSULAMENTO EM PEDIDO (`src/pedido.py`):
   - Deve possuir `self.id` (recebido no construtor `id`) e `self.itens` (lista vazia).
   - Implemente `adicionar_item(self, item)` para adicionar `ItemPedido` em `self.itens`.
   - Implemente `calcular_total() -> float` iterando sobre `self.itens` e chamando
     exclusivamente `item.calcular_subtotal()` de cada item.
   - Remova nomes legados (`numero_pedido`, `produtos`, `adicionar_produto()` e
     `calcular_valor_final()`).

Missão para o Agente:
- Leia `src/produto.py`, `src/item_pedido.py`, `src/pedido.py` e `tests/test_domain.py`.
- Proponha edições com `edit_file` estritamente nos arquivos de `src/`.
- Não modifique o arquivo `tests/test_domain.py`.
- Ao terminar, execute `run_tests` e, quando todos os testes passarem, execute `finish`.
```

---

<!-- Slide 8: Diagrama UML -->

## Diagrama UML

```mermaid
classDiagram
    class Pedido {
        +int id
        +List~ItemPedido~ itens
        +adicionar_item(item: ItemPedido)
        +calcular_total() float
    }

    class ItemPedido {
        +int quantidade
        +Produto produto
        +calcular_subtotal() float
    }

    class Produto {
        +int id
        +String nome
        +float preco
    }

    Pedido "1" *-- "1..*" ItemPedido : Composição
    ItemPedido "*" o-- "1" Produto : Agregação
```

---

<!-- Slide 9: Fork -->

## Fork do Repositório

- **Repositório do experimento:** [https://github.com/adonisoliveiradasilva/ark](https://github.com/adonisoliveiradasilva/ark)
- **Requisitos:** Git e Python 3.11+
- **Guia completo:** disponível no arquivo `guia_configuracao_ark.md`

---

<!-- Slide 10: Tutorial Rápido - Parte 1 -->

## Tutorial Rápido — Parte 1: Ambiente

**1. Clonar o repositório:**
```bash
git clone https://github.com/adonisoliveiradasilva/ark.git
cd ark
```

**2. Criar e ativar o ambiente virtual (`venv`):**
- **Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  ```
- **Ubuntu (Linux):**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

**3. Instalar dependências:**
```bash
pip install -r requirements.txt
```

---

<!-- Slide 11: Tutorial Rápido - Parte 2 -->

## Tutorial Rápido — Parte 2: API e Execução

**4. Gerar e configurar a chave do Google AI Studio (`aistudio.google.com`):**
- **Windows (PowerShell):**
  ```powershell
  $env:OPENAI_API_KEY="SUA_CHAVE_AQUI"
  ```
- **Ubuntu (Linux):**
  ```bash
  export OPENAI_API_KEY="SUA_CHAVE_AQUI"
  ```

**5. Escrever o prompt e executar o Ark:**
- Edite `test_workspace/uml_001_refactoring/prompt.txt` com base no Diagrama UML.
- Rode no terminal:
  ```bash
  python run_ark.py ./test_workspace/uml_001_refactoring
  ```
- Aprove ou rejeite cada edição proposta em `Authorize edit? [y/N]:`.

**6. Coletar o log:**
- Abra `agent_trace.log` na raiz do projeto, copie **todo o conteúdo** e cole no Formulário *(atenção: o log é sobrescrito a cada nova execução)*.

---

<!-- Slide 12: Formulário -->

## Formulário de Avaliação

- **Link para o questionário pós-experimento:**  
  [Acessar Formulário no Google Forms](https://docs.google.com/forms/d/e/1FAIpQLSdF0mZvuluX_eT-zBBbtPilOTSC8b0DiwH1zRaTonD46kG2Lw/viewform?usp=publish-editor)

```text
https://docs.google.com/forms/d/e/1FAIpQLSdF0mZvuluX_eT-zBBbtPilOTSC8b0DiwH1zRaTonD46kG2Lw/viewform?usp=publish-editor
```

---

<!-- Slide 13: Encerramento -->

<p align="center">
  <img src="imagens/logo-ufop.png" alt="Logo UFOP" height="90" />
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="imagens/logo-lecomp.png" alt="Logo LECoMP" height="90" />
</p>

# Obrigado!

**LECoMP** — Laboratório de Estudos em Computação do Médio Piracicaba  
Sistemas de Informação — Universidade Federal de Ouro Preto (UFOP)