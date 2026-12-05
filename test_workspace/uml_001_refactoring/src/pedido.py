from src.item_pedido import ItemPedido


class Pedido:
    def __init__(self, numero_pedido):
        self.numero_pedido = numero_pedido
        self.produtos = []

    def adicionar_produto(self, codigo, descricao, valor_unitario, qtd):
        item = ItemPedido(codigo, descricao, valor_unitario, qtd)
        self.produtos.append(item)

    def calcular_valor_final(self):
        total = 0.0
        for item in self.produtos:
            total += item.valor_unitario * item.qtd
        return total