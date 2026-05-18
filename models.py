from database import Database

banco = Database()

class Jogador:
    def __init__(self):
        self.id = 0
        self.nome = ""
        self.login = ""
        self.senha = ""

class Sala:
    def __init__(self):
        self.id = 0
        self.nome = ""
        self.codigo = ""