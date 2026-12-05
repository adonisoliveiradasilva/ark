class Produto:
    def __init__(self, codigo, descricao, valor_unitario, quantidade=1):
        self.codigo = codigo
        self.descricao = descricao
        self.valor_unitario = valor_unitario
        self.quantidade = quantidade

    def calcular_subtotal(self):
        return float(self.valor_unitario * self.quantidade)