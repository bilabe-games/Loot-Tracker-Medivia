# dialogs.py
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
                             QMessageBox, QListWidgetItem, QInputDialog,
                             QLineEdit, QGridLayout, QLabel, QCheckBox,
                             QComboBox, QDialogButtonBox, QListWidget, QTableWidget,
                             QHeaderView, QTableWidgetItem, QGroupBox)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIntValidator, QDoubleValidator
import os
import json
from datetime import datetime
from hunt_logic import HuntCalculator

class LoadHuntDialog(QDialog):
    def __init__(self, translator, parent=None, history_file='hunt_history.json'):
        super().__init__(parent)
        self.translator = translator
        self.setWindowTitle(self.translator.translate('load_hunt_dialog_title'))
        self.setGeometry(200, 200, 600, 400)
        self.history_file = history_file
        self.selected_hunt = None
        self.records = []
        layout = QVBoxLayout(self)
        self.hunt_list_widget = QListWidget()
        layout.addWidget(self.hunt_list_widget)
        self.load_history_data()
        button_layout = QHBoxLayout()
        load_button = QPushButton(self.translator.translate('load_hunt_dialog_load_button'))
        rename_button = QPushButton(self.translator.translate('load_hunt_dialog_rename_button'))
        cancel_button = QPushButton(self.translator.translate('load_hunt_dialog_cancel_button'))
        button_layout.addWidget(load_button)
        button_layout.addWidget(rename_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)
        load_button.clicked.connect(self.accept_selection)
        rename_button.clicked.connect(self.rename_selected_hunt)
        cancel_button.clicked.connect(self.reject)
        self.hunt_list_widget.itemDoubleClicked.connect(self.accept_selection)

    def load_history_data(self):
        self.hunt_list_widget.clear()
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    self.records = json.load(f)
                self.records.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
                for record in self.records:
                    display_text = record.get('hunt_name', f"Caçada de {record.get('timestamp', '')}")
                    item = QListWidgetItem(display_text)
                    item.setData(Qt.ItemDataRole.UserRole, record)
                    self.hunt_list_widget.addItem(item)
            except (json.JSONDecodeError, IOError) as e:
                QMessageBox.warning(self, self.translator.translate('error_title'), f"Não foi possível carregar o histórico: {e}")

    def rename_selected_hunt(self):
        selected_item = self.hunt_list_widget.currentItem()
        if not selected_item:
            QMessageBox.warning(self, self.translator.translate('warning_title'), self.translator.translate('no_selection_warning'))
            return
        record = selected_item.data(Qt.ItemDataRole.UserRole)
        current_name = record.get('hunt_name', "")
        new_name, ok = QInputDialog.getText(self, "Renomear Caçada", "Novo nome:", text=current_name)
        if ok and new_name.strip():
            record['hunt_name'] = new_name.strip()
            self.save_history_data()
            self.load_history_data()

    def save_history_data(self):
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.records, f, indent=2)
        except IOError as e:
            QMessageBox.critical(self, self.translator.translate('error_title'), f"Não foi possível salvar o histórico: {e}")

    def accept_selection(self):
        selected_item = self.hunt_list_widget.currentItem()
        if selected_item:
            self.selected_hunt = selected_item.data(Qt.ItemDataRole.UserRole)
            self.accept()
        else:
            QMessageBox.warning(self, self.translator.translate('warning_title'), self.translator.translate('no_selection_warning'))

    def get_selected_hunt(self):
        return self.selected_hunt

class ItemEditorDialog(QDialog):
    def __init__(self, item_data, translator, parent=None):
        super().__init__(parent)
        self.translator = translator
        self.setWindowTitle(self.translator.translate('add_edit_db_item_button'))
        self.item_data = item_data
        layout = QVBoxLayout(self)
        grid = QGridLayout()
        grid.addWidget(QLabel("Nome do Item:"), 0, 0)
        self.name_input = QLineEdit(self.item_data.get('name', ''))
        if 'name' in self.item_data and self.item_data['name']:
             self.name_input.setReadOnly(True)
        grid.addWidget(self.name_input, 0, 1)
        grid.addWidget(QLabel("Preço NPC:"), 1, 0)
        self.npc_price_input = QLineEdit(str(self.item_data.get('npc_price', self.item_data.get('price', 0))))
        grid.addWidget(self.npc_price_input, 1, 1)
        grid.addWidget(QLabel("Preço Market:"), 2, 0)
        self.market_price_input = QLineEdit(str(self.item_data.get('market_price', 0)))
        grid.addWidget(self.market_price_input, 2, 1)
        grid.addWidget(QLabel("Vendido em (NPCs):"), 3, 0)
        sellto_text = ', '.join(self.item_data.get('sellto', []))
        self.sellto_input = QLineEdit(sellto_text)
        grid.addWidget(self.sellto_input, 3, 1)
        self.stackable_checkbox = QCheckBox("Item é Estacável (stackable)")
        self.stackable_checkbox.setChecked(self.item_data.get('stackable', False))
        grid.addWidget(self.stackable_checkbox, 4, 0, 1, 2)
        layout.addLayout(grid)
        buttons = QHBoxLayout()
        save_btn = QPushButton(self.translator.translate('save_button'))
        cancel_btn = QPushButton(self.translator.translate('cancel_button'))
        buttons.addWidget(save_btn)
        buttons.addWidget(cancel_btn)
        layout.addLayout(buttons)
        save_btn.clicked.connect(self.on_save)
        cancel_btn.clicked.connect(self.reject)

    def on_save(self):
        try:
            float(self.npc_price_input.text())
            float(self.market_price_input.text())
        except ValueError:
            QMessageBox.warning(self, self.translator.translate('warning_title'), "Os campos de preço devem ser numéricos.")
            return
        if not self.name_input.text().strip():
            QMessageBox.warning(self, self.translator.translate('warning_title'), "O nome do item é obrigatório.")
            return
        self.accept()

    def get_data(self):
        return {
            "name": self.name_input.text().strip(),
            "npc_price": float(self.npc_price_input.text()),
            "market_price": float(self.market_price_input.text()),
            "sellto": [npc.strip() for npc in self.sellto_input.text().split(',')],
            "stackable": self.stackable_checkbox.isChecked()
        }

class SaveHuntDialog(QDialog):
    def __init__(self, translator, parent=None, default_name=""):
        super().__init__(parent)
        self.translator = translator
        self.setWindowTitle(self.translator.translate('save_hunt_dialog_title'))
        layout = QGridLayout(self)
        layout.addWidget(QLabel(self.translator.translate('save_hunt_dialog_hunt_name_label')), 0, 0)
        self.hunt_name_input = QLineEdit(default_name)
        layout.addWidget(self.hunt_name_input, 0, 1)
        layout.addWidget(QLabel(self.translator.translate('save_hunt_dialog_char_name_label')), 1, 0)
        self.char_name_input = QLineEdit()
        layout.addWidget(self.char_name_input, 1, 1)
        layout.addWidget(QLabel(self.translator.translate('save_hunt_dialog_vocation_label')), 2, 0)
        self.vocation_input = QComboBox()
        self.vocation_input.addItems(["", "Knight", "Mage", "Druid", "Archer"])
        layout.addWidget(self.vocation_input, 2, 1)
        layout.addWidget(QLabel(self.translator.translate('save_hunt_dialog_level_label')), 3, 0)
        self.level_input = QLineEdit()
        self.level_input.setValidator(QIntValidator(0, 9999))
        layout.addWidget(self.level_input, 3, 1)
        layout.addWidget(QLabel(self.translator.translate('save_hunt_dialog_ml_label')), 4, 0)
        self.ml_input = QLineEdit()
        self.ml_input.setValidator(QIntValidator(0, 9999))
        layout.addWidget(self.ml_input, 4, 1)
        layout.addWidget(QLabel(self.translator.translate('save_hunt_dialog_skills_label')), 5, 0)
        self.skills_input = QLineEdit()
        layout.addWidget(self.skills_input, 5, 1)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box, 6, 0, 1, 2)

    def get_data(self):
        return {
            "hunt_name": self.hunt_name_input.text().strip(),
            "character_profile": {
                "name": self.char_name_input.text().strip(),
                "vocation": self.vocation_input.currentText(),
                "level": int(self.level_input.text()) if self.level_input.text().isdigit() else 0,
                "ml": int(self.ml_input.text()) if self.ml_input.text().isdigit() else 0,
                "skills": self.skills_input.text().strip()
            }
        }

class InputDialogs:
    @staticmethod
    def get_text(parent, title, label, default_text=""):
        return QInputDialog.getText(parent, title, label, QLineEdit.EchoMode.Normal, default_text)

    @staticmethod
    def get_item(parent, title, label, items):
        return QInputDialog.getItem(parent, title, label, items, 0, False)

class ComparisonResultsDialog(QDialog):
    def __init__(self, comparison_data, translator, parent=None):
        super().__init__(parent)
        self.translator = translator
        self.setWindowTitle("Resultados da Comparação")
        self.setMinimumSize(700, 500)
        layout = QVBoxLayout(self)
        summary_group = QGroupBox("Resumo da Comparação")
        summary_layout = QGridLayout(summary_group)
        summary_layout.addWidget(QLabel("<b>Total de Caçadas:</b>"), 0, 0)
        summary_layout.addWidget(QLabel(str(comparison_data['total_hunts'])), 0, 1)
        summary_layout.addWidget(QLabel("<b>Lucro Líquido Médio:</b>"), 1, 0)
        net_profit_label = QLabel(f"{int(comparison_data['avg_net_profit'])} Gold")
        net_profit_label.setProperty("class", "positive" if comparison_data['avg_net_profit'] >= 0 else "negative")
        summary_layout.addWidget(net_profit_label, 1, 1)
        summary_layout.addWidget(QLabel("<b>Gold/h Médio:</b>"), 2, 0)
        gph_label = QLabel(f"{int(comparison_data['avg_gph'])} Gold/h")
        gph_label.setProperty("class", "positive" if comparison_data['avg_gph'] >= 0 else "negative")
        summary_layout.addWidget(gph_label, 2, 1)
        summary_layout.addWidget(QLabel("<b>Loot Bruto Total:</b>"), 1, 2)
        summary_layout.addWidget(QLabel(f"{int(comparison_data['total_gross'])} Gold"), 1, 3)
        summary_layout.addWidget(QLabel("<b>Loot Líquido Total:</b>"), 2, 2)
        summary_layout.addWidget(QLabel(f"{int(comparison_data['total_net'])} Gold"), 2, 3)
        layout.addWidget(summary_group)
        loot_group = QGroupBox("Loot Total Agregado")
        loot_layout = QVBoxLayout(loot_group)
        self.loot_table = QTableWidget()
        self.loot_table.setColumnCount(4)
        self.loot_table.setHorizontalHeaderLabels(["Item", "Quantidade Total", "Preço Médio", "Valor Total"])
        self.loot_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.loot_table.setSortingEnabled(True)
        self.populate_loot_table(comparison_data['combined_loot'], comparison_data['item_definitions'])
        loot_layout.addWidget(self.loot_table)
        layout.addWidget(loot_group)

    def populate_loot_table(self, combined_loot, item_definitions):
        for item_name, qty in sorted(combined_loot.items()):
            row_pos = self.loot_table.rowCount()
            self.loot_table.insertRow(row_pos)
            # --- INÍCIO DA ALTERAÇÃO ---
            price = HuntCalculator.get_market_price_preferentially(item_name, item_definitions)
            # --- FIM DA ALTERAÇÃO ---
            self.loot_table.setItem(row_pos, 0, QTableWidgetItem(item_name))
            self.loot_table.setItem(row_pos, 1, QTableWidgetItem(str(qty)))
            self.loot_table.setItem(row_pos, 2, QTableWidgetItem(str(int(price))))
            self.loot_table.setItem(row_pos, 3, QTableWidgetItem(str(int(price * qty))))

class SupplyEditorDialog(QDialog):
    def __init__(self, supply_data=None, parent=None):
        super().__init__(parent)
        self.supply_data = supply_data or {}
        self.setWindowTitle("Adicionar/Editar Suprimento")
        layout = QGridLayout(self)
        layout.addWidget(QLabel("Nome do Suprimento:"), 0, 0)
        self.name_input = QLineEdit(self.supply_data.get('name', ''))
        layout.addWidget(self.name_input, 0, 1)
        layout.addWidget(QLabel("Preço:"), 1, 0)
        self.price_input = QLineEdit(str(self.supply_data.get('price', 0)))
        self.price_input.setValidator(QDoubleValidator(0, 999999, 2))
        layout.addWidget(self.price_input, 1, 1)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box, 2, 0, 1, 2)

    def get_data(self):
        name = self.name_input.text().strip()
        price_text = self.price_input.text().strip().replace(',', '.')
        if not name or not price_text:
            return None
        try:
            price = float(price_text)
            return {"name": name, "price": price}
        except ValueError:
            return None

class SuppliesManagerDialog(QDialog):
    def __init__(self, supplies, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.setWindowTitle("Gerenciar Suprimentos Padrão")
        self.setMinimumSize(400, 500)
        layout = QVBoxLayout(self)
        self.supplies_table = QTableWidget()
        self.supplies_table.setColumnCount(2)
        self.supplies_table.setHorizontalHeaderLabels(["Nome", "Preço"])
        self.supplies_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.supplies_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.supplies_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.supplies_table)
        self.populate_table(supplies)
        buttons_layout = QHBoxLayout()
        add_btn = QPushButton("Adicionar")
        edit_btn = QPushButton("Editar")
        remove_btn = QPushButton("Remover")
        buttons_layout.addWidget(add_btn)
        buttons_layout.addWidget(edit_btn)
        buttons_layout.addWidget(remove_btn)
        layout.addLayout(buttons_layout)
        main_buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        layout.addWidget(main_buttons)
        add_btn.clicked.connect(self.add_supply)
        edit_btn.clicked.connect(self.edit_supply)
        remove_btn.clicked.connect(self.remove_supply)
        self.supplies_table.doubleClicked.connect(self.edit_supply)
        main_buttons.accepted.connect(self.save_supplies)
        main_buttons.rejected.connect(self.reject)

    def populate_table(self, supplies):
        self.supplies_table.setRowCount(len(supplies))
        for row, supply in enumerate(supplies):
            self.supplies_table.setItem(row, 0, QTableWidgetItem(supply.get("name")))
            self.supplies_table.setItem(row, 1, QTableWidgetItem(str(supply.get("price"))))

    def add_supply(self):
        editor = SupplyEditorDialog(parent=self)
        if editor.exec():
            data = editor.get_data()
            if data:
                row_pos = self.supplies_table.rowCount()
                self.supplies_table.insertRow(row_pos)
                self.supplies_table.setItem(row_pos, 0, QTableWidgetItem(data['name']))
                self.supplies_table.setItem(row_pos, 1, QTableWidgetItem(str(data['price'])))

    def edit_supply(self):
        selected_row = self.supplies_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Seleção Inválida", "Por favor, selecione um suprimento para editar.")
            return
        supply_data = {
            "name": self.supplies_table.item(selected_row, 0).text(),
            "price": self.supplies_table.item(selected_row, 1).text()
        }
        editor = SupplyEditorDialog(supply_data, self)
        if editor.exec():
            data = editor.get_data()
            if data:
                self.supplies_table.setItem(selected_row, 0, QTableWidgetItem(data['name']))
                self.supplies_table.setItem(selected_row, 1, QTableWidgetItem(str(data['price'])))

    def remove_supply(self):
        selected_row = self.supplies_table.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, "Seleção Inválida", "Por favor, selecione um suprimento para remover.")
            return
        reply = QMessageBox.question(self, 'Confirmar Remoção', 
            f"Você tem certeza que deseja remover o suprimento '{self.supplies_table.item(selected_row, 0).text()}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self.supplies_table.removeRow(selected_row)

    def save_supplies(self):
        new_supplies = []
        for row in range(self.supplies_table.rowCount()):
            try:
                name = self.supplies_table.item(row, 0).text()
                price = float(self.supplies_table.item(row, 1).text())
                new_supplies.append({"name": name, "price": price})
            except (ValueError, AttributeError):
                continue
        all_defs = self.data_manager.load_definitions()
        all_defs['supplies'] = new_supplies
        self.data_manager.save_definitions(all_defs)
        self.accept()