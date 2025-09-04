# data_manager.py
import json
import os
from PyQt6.QtWidgets import QMessageBox
from config import (CONFIG_DB, LAYOUT_FILE, STATE_FILE, PRESET_FILE,
                    DEFAULT_SUPPLIES, SETTINGS_FILE, MEDIVIA_FOLDER_KEY) # ADICIONADO MEDIVIA_FOLDER_KEY AQUI

class DataManager:
    def __init__(self, data_dir, translator):
        self.data_dir = data_dir
        self.translator = translator

    def load_layout(self):
        p = os.path.join(self.data_dir, LAYOUT_FILE)
        if os.path.exists(p):
            try:
                with open(p, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                pass
        return {"width": 1200, "height": 850, "splitter": [600, 600], "vertical_splitter": [550, 300]}

    def save_layout(self, width, height, splitter_sizes, vertical_splitter_sizes):
        cfg = {'width': width, 'height': height,
               'splitter': splitter_sizes,
               'vertical_splitter': vertical_splitter_sizes}
        try:
            with open(os.path.join(self.data_dir, LAYOUT_FILE), 'w', encoding='utf-8') as f:
                json.dump(cfg, f, indent=2)
        except IOError:
            pass

    def load_definitions(self):
        p = os.path.join(self.data_dir, CONFIG_DB)
        db_data = {'items': [], 'supplies': DEFAULT_SUPPLIES}
        if os.path.exists(p):
            try:
                with open(p, 'r', encoding='utf-8') as f:
                    raw = json.load(f)
                    
                    if isinstance(raw, list):
                        converted_items = []
                        for item in raw:
                            if isinstance(item, dict):
                                converted_items.append({
                                    'name': item.get('name'),
                                    'npc_price': item.get('price', 0),
                                    'market_price': 0,
                                    'stackable': item.get('stackable', False),
                                    'sellto': item.get('sellto', [])
                                })
                        db_data['items'] = converted_items
                        self.save_definitions(db_data)
                        return db_data
                    
                    elif isinstance(raw, dict):
                        if 'items' in raw and isinstance(raw['items'], list):
                            db_data['items'] = raw['items']
                        if 'supplies' in raw and isinstance(raw['supplies'], list) and raw['supplies']:
                            db_data['supplies'] = raw['supplies']
            except (json.JSONDecodeError, IOError):
                pass
        return db_data

    def save_definitions(self, db_data):
        p = os.path.join(self.data_dir, CONFIG_DB)
        try:
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(db_data, f, indent=2, ensure_ascii=False)
        except IOError as e:
            QMessageBox.critical(None, self.translator.translate('error_title'), f"Não foi possível salvar o banco de dados: {e}")

    def load_settings(self):
        settings_path = os.path.join(self.data_dir, SETTINGS_FILE)
        settings = {} # Inicializa com um dicionário vazio

        if os.path.exists(settings_path):
            try:
                with open(settings_path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
            except (json.JSONDecodeError, IOError):
                # Se houver erro na leitura, as configurações permanecerão vazias
                pass

        # Define valores padrão para as chaves, incluindo a lógica para medivia_folder_path
        # Idioma
        if 'language' not in settings:
            settings['language'] = 'pt_BR'

        
        # AFK ignore defaults
        if 'ignore_time_gaps_enabled' not in settings:
            settings['ignore_time_gaps_enabled'] = False
        if 'ignore_time_gap_threshold' not in settings:
            settings['ignore_time_gap_threshold'] = 5
# Monstros ignorados
        if 'ignored_monsters' not in settings:
            settings['ignored_monsters'] = []

        # Itens ignorados
        if 'ignored_items' not in settings:
            settings['ignored_items'] = []

        # Suprimentos personalizados
        if 'custom_supplies' not in settings:
            settings['custom_supplies'] = []

        # Caminho da pasta Medivia
        # Verifica se a chave está ausente OU se o valor é uma string vazia
        if MEDIVIA_FOLDER_KEY not in settings or not settings.get(MEDIVIA_FOLDER_KEY):
            settings[MEDIVIA_FOLDER_KEY] = os.path.join(os.path.expanduser('~'), 'medivia')

        return settings

    def save_settings(self, settings):
        settings_path = os.path.join(self.data_dir, SETTINGS_FILE)
        try:
            with open(settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2)
        except IOError as e:
            QMessageBox.critical(None, self.translator.translate('error_title'), f"Não foi possível salvar as configurações: {e}")

    def save_hunt_record(self, record_data):
        sf = os.path.join(self.data_dir, STATE_FILE)
        arr = self.load_hunt_history()
        arr.append(record_data)
        try:
            with open(sf, 'w', encoding='utf-8') as f:
                json.dump(arr, f, indent=2)
        except IOError:
            pass

    def load_hunt_history(self):
        sf = os.path.join(self.data_dir, STATE_FILE)
        if os.path.exists(sf):
            try:
                with open(sf, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return []

    def save_player_preset(self, preset_name, player_supplies_data):
        preset_file = os.path.join(self.data_dir, PRESET_FILE)
        presets = self.load_player_presets()
        presets[preset_name] = player_supplies_data
        try:
            with open(preset_file, 'w', encoding='utf-8') as f:
                json.dump(presets, f, indent=2)
        except IOError:
            pass

    def load_player_presets(self):
        preset_file = os.path.join(self.data_dir, PRESET_FILE)
        if not os.path.exists(preset_file):
            return {}
        try:
            with open(preset_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return {}