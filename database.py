import os
import sqlite3
from flask import g

class Database():

    def __init__(self):
        self.caminho_banco = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'banco.db')

    def get_conn(self):
        if 'db' not in g:
            g.db = sqlite3.connect(self.caminho_banco)
            g.db.row_factory = sqlite3.Row
        return g.db

    def execute_non_query(self, sql, *params):
        conn = self.get_conn()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()

    def execute_query(self, sql, *params):
        conn = self.get_conn()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        return cursor.fetchall()
