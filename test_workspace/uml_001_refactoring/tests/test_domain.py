import pytest
from src.produto import Produto
from src.item_pedido import ItemPedido
from src.pedido import Pedido

def test_arquitetura_item_pedido_nao_deve_herdar_produto():
    # Valida o princípio de Composição sobre Herança ditado pelo UML
    assert not issubclass(ItemPedido, Produto), "Erro Arquitetural: ItemPedido não deve herdar de Produto. Use Composição."

def test_item_pedido_deve_conter_objeto_produto():
    produto = Produto(id=1, nome="Teclado", preco=150.0)
    # A assinatura do construtor deve exigir um objeto Produto, e não atributos soltos
    item = ItemPedido(produto=produto, quantidade=2)
    
    assert hasattr(item, 'produto'), "ItemPedido deve ter um atributo 'produto'."
    assert item.produto.nome == "Teclado"
    assert item.calcular_subtotal() == 300.0

def test_pedido_calcula_total_usando_encapsulamento(mocker):
    produto1 = Produto(1, "Notebook", 5000.0)
    item1 = ItemPedido(produto=produto1, quantidade=1)
    
    pedido = Pedido(id=1)
    pedido.adicionar_item(item1)
    
    # Usa um 'spy' (mocker) para garantir que calcular_total chame o método interno do Item
    # Isso impede a IA de fazer a "gambiarra" de calcular tudo no for loop.
    spy = mocker.spy(item1, 'calcular_subtotal')
    
    assert pedido.calcular_total() == 5000.0
    spy.assert_called_once(), "O Pedido deve chamar item.calcular_subtotal() para respeitar o encapsulamento."