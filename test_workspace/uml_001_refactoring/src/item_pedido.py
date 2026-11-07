from src.produto import Produto

class ItemPedido(Produto):
    def __init__(self, id, nome, preco, quantidade):
        super().__init__(id, nome, preco)
        self.quantidade = quantidade
        
    def calcular_subtotal(self):
        return self.preco * self.quantidade