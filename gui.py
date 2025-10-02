import tkinter as tk
from tkinter import messagebox, ttk
from database import DatabaseManager 
from logger import Logger
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import pandas as pd
import matplotlib.dates as mdates


class AppGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Mercados Andreazza - Sistema de Gerenciamento de Vendas")
        self.geometry("800x600+100+100") 
        
        self.db = DatabaseManager()
        self.logger = Logger()
        
        if not self.db.connect():
            messagebox.showerror("Erro de Inicialização", "Não foi possível conectar ao banco de dados MySQL. Verifique o arquivo error.log.")
            self.destroy() 
            return
        self.db.close() 
        
        self.withdraw()
        self.show_login()

    def show_login(self):
        self.login_window = LoginWindow(self)
        
    def show_main(self, user_info):
        self.login_window.destroy()
        self.deiconify() 
        self.main_window = MainScreen(self, user_info) 
        self.main_window.pack(expand=True, fill='both')


class LoginWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.master = master
        self.title("Login")
        self.geometry("300x200")
        
        self.grab_set() 
        self.focus_force() 
        
        # Widgets de Login
        tk.Label(self, text="Usuário:").pack(pady=5)
        self.username_entry = tk.Entry(self)
        self.username_entry.pack(pady=5)

        tk.Label(self, text="Senha:").pack(pady=5)
        self.password_entry = tk.Entry(self, show="*")
        self.password_entry.pack(pady=5)

        login_btn = tk.Button(self, text="Entrar", command=self.attempt_login)
        login_btn.pack(pady=10)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        
    def on_closing(self):
        self.master.destroy() 

    def attempt_login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        user_info = self.master.db.check_login(username, password)
        
        if user_info:
            messagebox.showinfo("Sucesso", "Login efetuado com sucesso!")
            self.master.show_main(user_info)
        else:
            messagebox.showerror("Erro", "Usuário ou senha inválidos!")
            self.master.logger.log_error(f"Tentativa de login falhou para o usuário: {username}")


class MainScreen(tk.Frame):
    def __init__(self, master, user_info):
        super().__init__(master)
        self.master = master
        self.db = master.db
        
        self.logger = master.logger 
        self.db = master.db
        
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill='both', padx=10, pady=10)
        
        self.create_product_tab()
        self.create_sales_tab()
        self.create_chart_tab()

    def create_product_tab(self):
        self.produtos_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.produtos_frame, text='Produtos')

        input_frame = ttk.LabelFrame(self.produtos_frame, text=" Cadastro de Produto ", padding="10")
        input_frame.pack(fill='x', padx=5, pady=5)

        ttk.Label(input_frame, text="Nome:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.prod_nome_entry = ttk.Entry(input_frame, width=30)
        self.prod_nome_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Preço:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.prod_preco_entry = ttk.Entry(input_frame, width=15)
        self.prod_preco_entry.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        ttk.Label(input_frame, text="Estoque:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.prod_estoque_entry = ttk.Entry(input_frame, width=15)
        self.prod_estoque_entry.grid(row=2, column=1, padx=5, pady=5, sticky="w")

        add_btn = ttk.Button(input_frame, text="Adicionar Produto", command=self.add_new_product)
        add_btn.grid(row=3, column=0, columnspan=2, pady=10)

        ttk.Label(self.produtos_frame, text="Lista de Produtos:").pack(pady=10)
        
        self.produtos_tree = ttk.Treeview(self.produtos_frame, columns=("ID", "Nome", "Preco", "Estoque"), show='headings')
        self.produtos_tree.heading("ID", text="ID", anchor="center")
        self.produtos_tree.heading("Nome", text="Nome")
        self.produtos_tree.heading("Preco", text="Preço")
        self.produtos_tree.heading("Estoque", text="Estoque")
        self.produtos_tree.pack(fill='both', expand=True)

        self.load_produtos()


    def add_new_product(self):
        nome = self.prod_nome_entry.get()
        preco_str = self.prod_preco_entry.get()
        estoque_str = self.prod_estoque_entry.get()

        if not nome or not preco_str or not estoque_str:
            messagebox.showerror("Erro de Entrada", "Todos os campos devem ser preenchidos.")
            return

        try:
            preco = float(preco_str)
            estoque = int(estoque_str)
        except ValueError:
            messagebox.showerror("Erro de Entrada", "Preço e Estoque devem ser números válidos.")
            return
            
        if self.db.create_produto(nome, preco, estoque):
            messagebox.showinfo("Sucesso", f"Produto '{nome}' adicionado com sucesso!")
            
            self.prod_nome_entry.delete(0, 'end')
            self.prod_preco_entry.delete(0, 'end')
            self.prod_estoque_entry.delete(0, 'end')
            self.load_produtos() 
            
            if hasattr(self, 'venda_manager'):
                self.venda_manager.load_combobox_data()
        else:
            messagebox.showerror("Erro", "Falha ao adicionar produto. Verifique o error.log.")


    def load_produtos(self):
        for item in self.produtos_tree.get_children():
            self.produtos_tree.delete(item)
            
        produtos = self.db.read_produtos()
        
        for produto in produtos:
            self.produtos_tree.insert('', 'end', values=produto)


    def create_sales_tab(self):
        self.vendas_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(self.vendas_frame, text='Clientes e Vendas')

        sales_notebook = ttk.Notebook(self.vendas_frame)
        sales_notebook.pack(expand=True, fill='both')

        clientes_tab = ttk.Frame(sales_notebook, padding="10")
        sales_notebook.add(clientes_tab, text='Cadastro de Clientes')
        self.setup_cliente_crud(clientes_tab)

        venda_tab = ttk.Frame(sales_notebook, padding="10")
        sales_notebook.add(venda_tab, text='Registrar Venda')
        self.venda_manager = VendaFrame(venda_tab, self.db, self.logger) 
        self.venda_manager.pack(expand=True, fill='both')


    def setup_cliente_crud(self, master_frame):
        
        input_frame = ttk.LabelFrame(master_frame, text=" Cadastro de Cliente ", padding="10")
        input_frame.pack(fill='x', padx=5, pady=5)

        ttk.Label(input_frame, text="Nome:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.cli_nome_entry = ttk.Entry(input_frame, width=30)
        self.cli_nome_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(input_frame, text="Telefone:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.cli_tel_entry = ttk.Entry(input_frame, width=30)
        self.cli_tel_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(input_frame, text="Email:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.cli_email_entry = ttk.Entry(input_frame, width=30)
        self.cli_email_entry.grid(row=2, column=1, padx=5, pady=5)

        add_btn = ttk.Button(input_frame, text="Adicionar Cliente", command=self.add_new_cliente)
        add_btn.grid(row=3, column=0, columnspan=2, pady=10)

        ttk.Label(master_frame, text="Lista de Clientes:").pack(pady=10)
        
        self.clientes_tree = ttk.Treeview(master_frame, columns=("ID", "Nome", "Telefone", "Email"), show='headings')
        self.clientes_tree.heading("ID", text="ID", anchor="center")
        self.clientes_tree.heading("Nome", text="Nome")
        self.clientes_tree.heading("Telefone", text="Telefone")
        self.clientes_tree.heading("Email", text="Email")
        self.clientes_tree.pack(fill='both', expand=True)

        self.load_clientes()


    def add_new_cliente(self):
        nome = self.cli_nome_entry.get()
        telefone = self.cli_tel_entry.get()
        email = self.cli_email_entry.get()

        if not nome or not telefone:
            messagebox.showerror("Erro de Entrada", "Nome e Telefone são obrigatórios.")
            return
            
        if self.db.create_cliente(nome, telefone, email):
            messagebox.showinfo("Sucesso", f"Cliente '{nome}' adicionado com sucesso!")
            
            self.cli_nome_entry.delete(0, 'end')
            self.cli_tel_entry.delete(0, 'end')
            self.cli_email_entry.delete(0, 'end')
            self.load_clientes()
            
            if hasattr(self, 'venda_manager'):
                self.venda_manager.load_combobox_data()
        else:
            messagebox.showerror("Erro", "Falha ao adicionar cliente. Verifique o error.log.")


    def load_clientes(self):
        for item in self.clientes_tree.get_children():
            self.clientes_tree.delete(item)
            
        clientes = self.db.read_clientes()
        
        for cliente in clientes:
            self.clientes_tree.insert('', 'end', values=cliente)

    def create_chart_tab(self):
        self.chart_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.chart_frame, text='Gráfico de Vendas')
        
        tk.Button(self.chart_frame, text="Gerar Gráfico de Vendas (Últimos 7 dias)", command=self.generate_sales_plot).pack(pady=10)

    def generate_sales_plot(self):
        df = self.db.get_vendas_por_periodo(periodo='7 day')
        
        if df.empty or len(df) < 1:
            messagebox.showinfo("Gráfico", "Não há dados de vendas suficientes para gerar o gráfico.")
            return

        fig = Figure(figsize=(6, 4), dpi=100)
        ax = fig.add_subplot(111)
        
        df['Dia'] = pd.to_datetime(df['Dia']) 
        
        ax.bar(df['Dia'], df['TotalVendas'], color='teal')
        
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        
        ax.xaxis.set_major_locator(mdates.DayLocator()) 
        
        ax.set_title('Total de Vendas nos Últimos 7 Dias')
        ax.set_xlabel('Data')
        ax.set_ylabel('Total de Vendas (R$)')
        fig.autofmt_xdate(rotation=45)
        
        fig.tight_layout()
        
        for widget in self.chart_frame.winfo_children():
            if isinstance(widget, tk.Canvas):
                widget.destroy()
        
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas_widget = canvas.get_tk_widget()
        canvas_widget.pack(expand=True, fill='both')
        canvas.draw()
        
class VendaFrame(tk.Frame):
    def __init__(self, master, db, logger):
        super().__init__(master)
        self.db = db
        self.logger = logger
        self.current_items = [] 
        paned_window = ttk.PanedWindow(self, orient=tk.VERTICAL)
        paned_window.pack(fill='both', expand=True, padx=5, pady=5)
        
        top_frame = ttk.Frame(paned_window) 
        bottom_frame = ttk.Frame(paned_window) 
        paned_window.add(top_frame, weight=3)
        paned_window.add(bottom_frame, weight=7)
        
        self.setup_selectors(top_frame)

        self.setup_items_table(bottom_frame)
        self.update_items_table() 


    def setup_selectors(self, master_frame):
        input_frame = ttk.LabelFrame(master_frame, text=" Seleção ", padding="10")
        input_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Label(input_frame, text="Cliente:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.cliente_var = tk.StringVar()
        self.cliente_cbox = ttk.Combobox(input_frame, textvariable=self.cliente_var, state='readonly', width=40)
        self.cliente_cbox.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        
        ttk.Label(input_frame, text="Produto:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.produto_var = tk.StringVar()
        self.produto_cbox = ttk.Combobox(input_frame, textvariable=self.produto_var, state='readonly', width=40)
        self.produto_cbox.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        
        ttk.Label(input_frame, text="Qtd:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.quantidade_entry = ttk.Entry(input_frame, width=10)
        self.quantidade_entry.grid(row=2, column=1, padx=5, pady=5, sticky="w")

        add_item_btn = ttk.Button(input_frame, text="Adicionar Item", command=self.add_item_to_list)
        add_item_btn.grid(row=2, column=2, padx=10, pady=5)
        
        self.load_combobox_data()
        
    def setup_items_table(self, master_frame):
        
        self.items_tree = ttk.Treeview(master_frame, columns=("ID", "Produto", "Qtd", "PrecoUnit", "Subtotal"), show='headings')
        self.items_tree.heading("ID", text="ID", anchor="center")
        self.items_tree.heading("Produto", text="Produto")
        self.items_tree.heading("Qtd", text="Qtd")
        self.items_tree.heading("PrecoUnit", text="Preço Unit.")
        self.items_tree.heading("Subtotal", text="Subtotal")
        self.items_tree.column("ID", width=40)
        self.items_tree.pack(fill='both', expand=True, padx=5, pady=5)
        
        footer_frame = ttk.Frame(master_frame)
        footer_frame.pack(fill='x', padx=5, pady=5)

        self.total_label = ttk.Label(footer_frame, text="Total da Venda: R$ 0.00", font=('Arial', 12, 'bold'))
        self.total_label.pack(side='left', padx=10)
        
        finalize_btn = ttk.Button(footer_frame, text="FINALIZAR VENDA", command=self.finalize_venda)
        finalize_btn.pack(side='right', padx=10)


    def load_combobox_data(self):
        
        clientes_db = self.db.read_clientes()
        self.cliente_map = {f"{c[0]} - {c[1]}": c[0] for c in clientes_db} 
        self.cliente_cbox['values'] = list(self.cliente_map.keys())
        
        produtos_db = self.db.read_produtos()
        self.produto_map = {f"{p[1]} (R$ {float(p[2]):.2f})": {'id': p[0], 'preco': float(p[2]), 'estoque': p[3]} for p in produtos_db}
        self.produto_cbox['values'] = list(self.produto_map.keys())


    def add_item_to_list(self):
        prod_selecionado = self.produto_var.get()
        qtd_str = self.quantidade_entry.get()
        
        if not prod_selecionado or not qtd_str:
            messagebox.showerror("Erro", "Selecione um produto e insira a quantidade.")
            return

        try:
            quantidade = int(qtd_str)
            if quantidade <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Erro", "Quantidade inválida.")
            return
            
        prod_info = self.produto_map.get(prod_selecionado)
        if not prod_info: return
        
        if quantidade > prod_info['estoque']:
            messagebox.showerror("Erro", f"Estoque insuficiente. Disponível: {prod_info['estoque']}")
            return

        subtotal = quantidade * prod_info['preco']
        
        item_data = {
            'id_produto': prod_info['id'],
            'nome': prod_selecionado,
            'quantidade': quantidade,
            'preco_unit': prod_info['preco'],
            'subtotal': subtotal
        }
        self.current_items.append(item_data)
        
        self.quantidade_entry.delete(0, 'end')
        self.update_items_table()


    def update_items_table(self):
        
        for item in self.items_tree.get_children():
            self.items_tree.delete(item)
        
        total = 0.0
        
        for i, item in enumerate(self.current_items):
            subtotal_float = float(item['subtotal']) 
            total += subtotal_float 
            
            self.items_tree.insert('', 'end', 
                                   values=(item['id_produto'], item['nome'].split(' (R$')[0], item['quantidade'], item['preco_unit'], f"R$ {subtotal_float:.2f}"))
        
        self.total_label.config(text=f"Total da Venda: R$ {total:.2f}")


    def finalize_venda(self):
        
        cliente_selecionado = self.cliente_var.get()
        
        if not cliente_selecionado:
            messagebox.showerror("Erro", "Selecione o Cliente para finalizar a venda.")
            return

        if not self.current_items:
            messagebox.showerror("Erro", "Adicione pelo menos um item à venda.")
            return
            
        id_cliente = self.cliente_map.get(cliente_selecionado)
        
        total_venda = sum(item['subtotal'] for item in self.current_items)

        itens_para_db = [
            (item['id_produto'], item['quantidade'], float(item['preco_unit']), float(item['subtotal']))
            for item in self.current_items
        ]
        
        if self.db.criar_nova_venda(id_cliente, total_venda, itens_para_db):
            messagebox.showinfo("Sucesso", f"Venda para o Cliente ID {id_cliente} registrada com sucesso!")
            
            self.current_items = []
            self.update_items_table()
            self.cliente_var.set('') 
            
            self.load_combobox_data() 
            
        else:
            messagebox.showerror("Erro de Transação", "Falha ao registrar a venda. Estoque insuficiente ou erro de DB. Verifique o error.log.")