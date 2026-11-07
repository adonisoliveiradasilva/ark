from src.item_pedido import ItemPedido

class Pedido:
    def __init__(self, id):
        self.id = id
        self.itens = []
        
    def adicionar_item(self, item):
        self.itens.append(item)
        
    def calcular_total(self):
        total = 0
        for item in self.itens:
            total += item.preco * item.quantidade
        return total