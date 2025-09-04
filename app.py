# app.py
import sys
import os
import json
from PyQt6.QtWidgets import QApplication
from main_window import MainWindow
from translation import Translator
from config import SETTINGS_FILE

def get_language_from_settings():
    """Lê a configuração de idioma antes de a app iniciar."""
    settings_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), SETTINGS_FILE)
    if os.path.exists(settings_path):
        try:
            with open(settings_path, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                return settings.get('language', 'pt_BR') # Padrão para Português
        except (IOError, json.JSONDecodeError):
            pass
    return 'pt_BR' # Padrão para Português

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    language = get_language_from_settings()
    translator = Translator(language)
    
    window = MainWindow(translator)
    window.show()
    sys.exit(app.exec())