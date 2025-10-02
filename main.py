from gui import AppGUI 
from logger import Logger 

if __name__ == "__main__":
    logger = Logger()
    try:
        app = AppGUI()
        app.mainloop()
    except Exception as e:
        logger.log_error(f"Erro fatal ao iniciar a aplicação: {e}")
