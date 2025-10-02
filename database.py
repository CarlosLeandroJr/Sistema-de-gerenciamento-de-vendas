import mysql.connector
from logger import Logger
import pandas as pd
import bcrypt 

class DatabaseManager:
    def __init__(self):
        self.host = "localhost" 
        self.user = "root" 
        self.password = "rafaelcoelho"
        self.database = "sistema_vendas" 
        self.logger = Logger()
        self.connection = None

    def connect(self):
        try:
            self.connection = mysql.connector.connect(
                host=self.host, user=self.user, password=self.password, database=self.database
            )
            return self.connection.is_connected()
        except mysql.connector.Error as err:
            self.logger.log_error(f"Erro de Conexão com o MySQL: {err}")
            return False

    def close(self):
        if self.connection and self.connection.is_connected():
            self.connection.close()

    def create_hash(self, password):
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        return hashed.decode('utf-8')

    def check_login(self, username, password):
        sql = "SELECT senha_hash FROM usuarios WHERE usuario = %s"
        
        if not self.connect():
            return False

        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, (username,))
            result = cursor.fetchone()
            self.close()

            if result:
                stored_hash = result[0].encode('utf-8')
                
                if bcrypt.checkpw(password.encode('utf-8'), stored_hash):
                    return True
            
            return False
            
        except mysql.connector.Error as err:
            self.logger.log_error(f"Erro ao verificar login: {err} | SQL: {sql}")
            self.close()
            return False

    def create_produto(self, nome, preco, estoque):
        sql = "INSERT INTO produtos (nome, preco, estoque) VALUES (%s, %s, %s)"
        return self._execute_query(sql, (nome, preco, estoque))

    def read_produtos(self):
        sql = "SELECT id, nome, preco, estoque FROM produtos"
        return self._fetch_all_query(sql)

    def update_produto(self, id, nome, preco, estoque):
        sql = "UPDATE produtos SET nome = %s, preco = %s, estoque = %s WHERE id = %s"
        return self._execute_query(sql, (nome, preco, estoque, id))
        
    def delete_produto(self, id):
        sql = "DELETE FROM produtos WHERE id = %s"
        return self._execute_query(sql, (id,))
        
    def create_cliente(self, nome, telefone, email):
        sql = "INSERT INTO clientes (nome, telefone, email) VALUES (%s, %s, %s)"
        return self._execute_query(sql, (nome, telefone, email))

    def read_clientes(self):
        sql = "SELECT id, nome, telefone, email FROM clientes"
        return self._fetch_all_query(sql)
    
    def update_cliente(self, id, nome, telefone, email):
        sql = "UPDATE clientes SET nome = %s, telefone = %s, email = %s WHERE id = %s"
        return self._execute_query(sql, (nome, telefone, email, id))

    def delete_cliente(self, id):
        sql = "DELETE FROM clientes WHERE id = %s"
        return self._execute_query(sql, (id,))

    def criar_nova_venda(self, id_cliente, total, itens):
        if not self.connect(): 
            return False

        cursor = self.connection.cursor()
        try:
            venda_sql = "INSERT INTO vendas (data, id_cliente, total) VALUES (NOW(), %s, %s)"
            cursor.execute(venda_sql, (id_cliente, total))
            
            venda_id = cursor.lastrowid
            
            item_sql = "INSERT INTO itens_venda (id_venda, id_produto, quantidade, preco_unitario, subtotal) VALUES (%s, %s, %s, %s, %s)"
            estoque_sql = "UPDATE produtos SET estoque = estoque - %s WHERE id = %s AND estoque >= %s"

            for item in itens:
                id_produto, quantidade, preco_unitario, subtotal = item
                
                item_values = (venda_id, id_produto, quantidade, preco_unitario, subtotal)
                cursor.execute(item_sql, item_values)

                cursor.execute(estoque_sql, (quantidade, id_produto, quantidade))
                
                if cursor.rowcount == 0:
                    raise Exception(f"Estoque insuficiente para o produto ID {id_produto}")

            self.connection.commit()
            return True
            
        except Exception as e:
            self.connection.rollback()
            self.logger.log_error(f"Transação de Venda Falhou. ROLLBACK. Erro: {e}")
            return False
            
        finally:
            cursor.close()
            self.close()

    def get_vendas_por_periodo(self, periodo='7 day'):
        sql = f"""
        SELECT 
            DATE(data) as dia,           
            SUM(total) as total_vendas 
        FROM vendas 
        WHERE data >= DATE_SUB(CURDATE(), INTERVAL {periodo})
        GROUP BY 
            DATE(data)                   
        ORDER BY dia;
        """
        data = self._fetch_all_query(sql)
        if data:
            columns = ['Dia', 'TotalVendas']
            return pd.DataFrame(data, columns=columns)
        return pd.DataFrame()

    def _execute_query(self, sql, values=None):
        if not self.connect(): return False
        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, values)
            self.connection.commit()
            return True
        except mysql.connector.Error as err:
            self.logger.log_error(f"Erro ao executar a query: {err} | SQL: {sql}")
            return False
        finally:
            cursor.close()
            self.close()

    def _fetch_all_query(self, sql, values=None):
        if not self.connect(): return []
        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, values)
            result = cursor.fetchall()
            return result
        except mysql.connector.Error as err:
            self.logger.log_error(f"Erro ao ler dados: {err} | SQL: {sql}")
            return []
        finally:
            cursor.close()
            self.close()