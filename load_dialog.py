# load_dialog.py
from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem, QCheckBox, QHBoxLayout, QPushButton, QMessageBox, QInputDialog, QHeaderView
from PyQt6.QtCore import Qt
import json, os
from datetime import datetime

class LoadHuntDialog(QDialog):
    def __init__(self, parent=None, history_file='hunt_history.json', translator=None):
        super().__init__(parent)
        self.translator = translator
        self.setWindowTitle(self.translator.translate('load_hunt_dialog_title'))
        self.setGeometry(200, 200, 700, 500)
        self.history_file = history_file
        self.selected_hunt = None
        self.comparison_hunts = []
        self.records = []

        layout = QVBoxLayout(self)

        self.hunt_table_widget = QTableWidget(0, 2)
        self.hunt_table_widget.setHorizontalHeaderLabels(["", "Hunt Details"])
        self.hunt_table_widget.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.hunt_table_widget.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.hunt_table_widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.hunt_table_widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.hunt_table_widget)

        self.load_history_data()

        button_layout = QHBoxLayout()
        load_button = QPushButton(self.translator.translate('load_hunt_dialog_load_button'))
        compare_button = QPushButton(self.translator.translate('load_hunt_dialog_compare_button'))
        rename_button = QPushButton(self.translator.translate('load_hunt_dialog_rename_button'))
        cancel_button = QPushButton(self.translator.translate('load_hunt_dialog_cancel_button'))
        
        button_layout.addWidget(load_button)
        button_layout.addWidget(compare_button)
        button_layout.addWidget(rename_button)
        button_layout.addWidget(cancel_button)
        layout.addLayout(button_layout)

        load_button.clicked.connect(self.accept_selection)
        compare_button.clicked.connect(self.accept_comparison)
        rename_button.clicked.connect(self.rename_selected_hunt)
        cancel_button.clicked.connect(self.reject)
        self.hunt_table_widget.itemDoubleClicked.connect(self.accept_selection)

    def load_history_data(self):
        self.hunt_table_widget.setRowCount(0)
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    self.records = json.load(f)
                
                self.records.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
                
                self.hunt_table_widget.setRowCount(len(self.records))
                for i, record in enumerate(self.records):
                    display_text = record.get('hunt_name')
                    if not display_text:
                        timestamp_str = record.get('timestamp', 'N/A')
                        try:
                            display_ts = datetime.fromisoformat(timestamp_str).strftime('%Y-%m-%d %H:%M:%S')
                        except ValueError:
                            display_ts = timestamp_str
                        net_profit = record.get('results', {}).get('net', 'N/A')
                        display_text = f"[{display_ts}] Net Profit: {int(net_profit) if isinstance(net_profit, (int,float)) else net_profit} Gold"
                    
                    checkbox = QCheckBox()
                    self.hunt_table_widget.setCellWidget(i, 0, checkbox)
                    
                    item = QTableWidgetItem(display_text)
                    item.setData(Qt.ItemDataRole.UserRole, record)
                    self.hunt_table_widget.setItem(i, 1, item)

            except (json.JSONDecodeError, IOError) as e:
                QMessageBox.warning(self, self.translator.translate('error_title'), f"Could not load hunt history: {e}")

    def rename_selected_hunt(self):
        selected_row = self.hunt_table_widget.currentRow()
        if selected_row < 0:
            QMessageBox.warning(self, self.translator.translate('warning_title'), self.translator.translate('no_selection_warning'))
            return

        item = self.hunt_table_widget.item(selected_row, 1)
        record = item.data(Qt.ItemDataRole.UserRole)
        current_name = record.get('hunt_name', "Unnamed Hunt")
        
        new_name, ok = QInputDialog.getText(self, self.translator.translate('load_hunt_dialog_rename_button'), "New hunt name:", text=current_name)

        if ok and new_name.strip():
            record_timestamp_to_find = record.get('timestamp')
            # Find the original record in the list and update it
            for original_record in self.records:
                if original_record.get('timestamp') == record_timestamp_to_find:
                    original_record['hunt_name'] = new_name.strip()
                    break
            self.save_history_data()
            self.load_history_data()

    def save_history_data(self):
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.records, f, indent=2)
        except IOError as e:
            QMessageBox.critical(self, self.translator.translate('error_title'), f"Could not save changes to history: {e}")

    def accept_selection(self):
        selected_row = self.hunt_table_widget.currentRow()
        if selected_row >= 0:
            self.selected_hunt = self.hunt_table_widget.item(selected_row, 1).data(Qt.ItemDataRole.UserRole)
            self.accept()
        else:
            QMessageBox.warning(self, self.translator.translate('warning_title'), self.translator.translate('no_selection_warning'))
            
    def accept_comparison(self):
        self.comparison_hunts = []
        for i in range(self.hunt_table_widget.rowCount()):
            if self.hunt_table_widget.cellWidget(i, 0).isChecked():
                record = self.hunt_table_widget.item(i, 1).data(Qt.ItemDataRole.UserRole)
                self.comparison_hunts.append(record)

        if self.comparison_hunts:
            self.accept()
        else:
            QMessageBox.warning(self, self.translator.translate('warning_title'), "Please check at least one hunt to compare.")


    def get_selected_hunt(self):
        return self.selected_hunt
        
    def get_comparison_hunts(self):
        return self.comparison_hunts