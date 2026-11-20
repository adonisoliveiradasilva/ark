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

* **Foco Restrito:** Ferramenta acadêmica de propósito específico e didático.
* **Isolamento Transacional:** Preserva os arquivos originais no *workspace*.
* **Edições Controladas:** Exige aprovação humana unificada no terminal.
* **Trava de Segurança:** *Rollback* automático após 20 iterações.

---

<!-- Slide 4: Como vai funcionar o experimento -->

## Como vai funcionar o experimento

![Fluxo do Quasi-Experimento com o Agente Ark](imagens/modelo-quasi-experimento.png)

### Etapas do Fluxo Experimental

1. **Ponto de partida**
   * **Workspace Ark (`uml_001_refactoring`):** 3 classes Python com erros de herança e encapsulamento + script de testes falhando.
   * **Insumo físico:** Diagrama de Classes UML (PDF).
2. **A bifurcação**
   * **Grupo A (Controle — *Vibe Coding*):** Iteração irrestrita (uso do agente sem os métodos previstos) e foco reativo no erro do console (*"Conserta aí pra mim"*).
   * **Grupo B (Experimental — Orquestração SASE):** Métodos de orquestração (Sabatina / *Mission Brief*) e foco na descrição e tradução do diagrama UML.
3. **Execução no Ark (*Loop* Agêntico)**
   * Leitura (`read_file`) $\rightarrow$ Proposta de *Diff* (`edit_file [Y/N]`) $\rightarrow$ Validação dos testes (`run_tests` / `finish`).
4. **Coleta e Análise**
   * **Dados quantitativos (logs):** `agent_trace.log` com total de tokens e iterações.
   * **Dados qualitativos (aluno):** Inspeção do *diff* (verificar se o resultado atende ao solicitado) e questionário (questões Likert e abertas).

---

<!-- Slide 5: Separação dos grupos -->

## Separação dos grupos A e B

> **Nota interna:** *Slide apenas para avaliação da forma de separar os grupos.*

* Dividir os alunos pela forma como estão dispostos na sala (por exemplo, lado esquerdo e lado direito).

---

<!-- Slide 6: Protocolo SASE -->

## Protocolo SASE

> **Restrição de apresentação:** *Slide apenas para o Grupo B.*

* **O *Mission Brief* (Tradução Arquitetural):** O diagrama UML é a única fonte da verdade. O seu primeiro *prompt* deve ser um manual de instruções definindo o vocabulário e os padrões de projeto exigidos.
* **Testes como Critério de Aceitação:** A digitação foi delegada, mas a validação é sua. Nunca aprove um *diff* (`[y/N]`) no terminal do Ark sem cruzar a proposta da IA com as restrições arquiteturais do seu *Mission Brief*.

---

<!-- Slide 7: Exemplo de Mission Brief -->

## Exemplo de *Mission Brief*

> **Restrição de apresentação:** *Slide apenas para o Grupo B.*

~~~text
[MISSION BRIEF - REFATORAÇÃO ARQUITETURAL UML]

Contexto:
As classes do sistema estão violando os princípios de Orientação a Objetos
e o Diagrama de Classes UML oficial.

Restrições Arquiteturais:
1. COMPOSIÇÃO: A classe ItemPedido NÃO DEVE herdar de Produto. Ela deve
   receber uma instância de Produto em seu construtor (atributo self.produto).
2. ENCAPSULAMENTO: A classe Pedido está invadindo os atributos internos dos
   itens. O método calcular_total() do Pedido deve iterar sobre self.itens
   chamando exclusivamente o método calcular_subtotal() de cada item.

Missão para o Agente:
• Leia os arquivos src/item_pedido.py e src/pedido.py.
• Proponha edições com edit_file estritamente para adequar as classes às regras 1 e 2.
• Não modifique o arquivo tests/test_domain.py.
• Ao terminar, execute run_tests e faça o finish.
~~~

---

<!-- Slide 8: Diagrama UML -->

## Diagrama UML

~~~mermaid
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
~~~

---

<!-- Slide 9: Fork -->

## Fork do Repositório

* **Repositório do experimento:** [https://github.com/adonisoliveiradasilva/ark](https://github.com/adonisoliveiradasilva/ark)

> **Pendência:** *Falta criar um documento ensinando a configurar o ARK.*

---

<!-- Slide 10: Formulário -->

## Formulário de Avaliação

* **Link para o questionário pós-experimento:**  
  [Acessar Formulário no Google Forms](https://docs.google.com/forms/d/e/1FAIpQLSdF0mZvuluX_eT-zBBbtPilOTSC8b0DiwH1zRaTonD46kG2Lw/viewform?usp=publish-editor)

~~~text
https://docs.google.com/forms/d/e/1FAIpQLSdF0mZvuluX_eT-zBBbtPilOTSC8b0DiwH1zRaTonD46kG2Lw/viewform?usp=publish-editor
~~~

---

<!-- Slide 11: Encerramento -->

<p align="center">
  <img src="imagens/logo-ufop.png" alt="Logo UFOP" height="90" />
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="imagens/logo-lecomp.png" alt="Logo LECoMP" height="90" />
</p>

# Obrigado!

**LECoMP** — Laboratório de Estudos em Computação do Médio Piracicaba  
Sistemas de Informação — Universidade Federal de Ouro Preto (UFOP)