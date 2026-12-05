import pytest
from src.produto import Produto
from src.item_pedido import ItemPedido
from src.pedido import Pedido


def test_estrutura_produto():
    produto = Produto(id=1, nome="Teclado", preco=150.0)
    assert produto.id == 1
    assert produto.nome == "Teclado"
    assert produto.preco == 150.0

    # Higiene arquitetural: garante remoção dos atributos e métodos legados fora do UML
    assert not hasattr(produto, "codigo")
    assert not hasattr(produto, "descricao")
    assert not hasattr(produto, "valor_unitario")
    assert not hasattr(produto, "quantidade")
    assert not hasattr(produto, "calcular_subtotal")


def test_arquitetura_item_pedido_nao_deve_herdar_produto():
    assert not issubclass(ItemPedido, Produto)


def test_item_pedido_deve_conter_objeto_produto():
    produto = Produto(id=1, nome="Teclado", preco=150.0)
    item = ItemPedido(produto=produto, quantidade=2)

    assert hasattr(item, "produto")
    assert item.produto is produto
    assert item.quantidade == 2
    assert item.produto.nome == "Teclado"

    subtotal = item.calcular_subtotal()
    assert isinstance(subtotal, float)
    assert subtotal == pytest.approx(300.0)

    # Garante remoção dos nomes legados fora do UML
    assert not hasattr(item, "qtd")
    assert not hasattr(item, "obter_valor")


def test_pedido_calcula_total_usando_encapsulamento(mocker):
    produto1 = Produto(1, "Notebook", 5000.0)
    item1 = ItemPedido(produto=produto1, quantidade=1)

    pedido = Pedido(id=1)
    assert pedido.id == 1
    assert pedido.itens == []

    pedido.adicionar_item(item1)
    assert len(pedido.itens) == 1

    spy = mocker.spy(item1, "calcular_subtotal")

    total = pedido.calcular_total()
    assert isinstance(total, float)
    assert total == pytest.approx(5000.0)
    assert spy.call_count == 1

    # Garante remoção dos atributos e métodos legados fora do UML
    assert not hasattr(pedido, "numero_pedido")
    assert not hasattr(pedido, "produtos")
    assert not hasattr(pedido, "adicionar_produto")
    assert not hasattr(pedido, "calcular_valor_final")