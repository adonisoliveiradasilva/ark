from src.produto import Produto


class ItemPedido(Produto):
    def __init__(self, codigo, descricao, valor_unitario, qtd):
        super().__init__(codigo, descricao, valor_unitario, qtd)
        self.qtd = qtd

    def obter_valor(self):
        return float(self.valor_unitario * self.qtd)