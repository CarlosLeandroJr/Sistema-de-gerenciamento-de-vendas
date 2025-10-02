import datetime

class Logger:
    def __init__(self, filename="error.log"):
        self.filename = filename

    def log_error(self, message):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] ERRO: {message}\n"
        
        try:
            with open(self.filename, 'a') as f:
                f.write(log_entry)
            print(f"Erro registrado: {message}")
        except Exception as e:
            print(f"Falha ao escrever no arquivo de log: {e}")