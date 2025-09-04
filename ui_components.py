# ui_components.py
from PyQt6.QtWidgets import (
QWidget, QHBoxLayout, QPushButton, QLabel, QLineEdit, QVBoxLayout, QTabWidget, QTableWidget, QHeaderView, QTableWidgetItem, QGroupBox, QGridLayout, QAbstractItemView, QSplitter, QCheckBox, QSpinBox, QFormLayout, QSplitter, QCheckBox, QSpinBox, QFormLayout
)
from PyQt6.QtCore import pyqtSignal


def _labels(translator, key, default):
    """Return translated header list or a default list if missing/wrong type."""
    try:
        vals = translator.translate(key)
        if isinstance(vals, list):
            return vals
    except Exception:
        pass
    return default


class ResultsDisplay(QWidget):
    
    def _labels(self, key, default):
        try:
            vals = self.translator.translate(key)
            if isinstance(vals, list):
                return vals
        except Exception:
            pass
        return default

    def __init__(self, translator):
        super().__init__()
        self.translator = translator
        self._main_layout = QVBoxLayout(self)

        # --- Distribuição por player (left) ---
        self.distribution_group = QGroupBox(self.translator.translate("distribution_group_title"))
        vbox_dist = QVBoxLayout(self.distribution_group)
        self.distribution_table = QTableWidget(0, 5)
        self.distribution_table.setHorizontalHeaderLabels(['Player','Supplies Cost','Profit Share (NPC)','Receives (NPC)','Receives (Market)'])
        header2 = self.distribution_table.horizontalHeader()
        header2.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header2.setStretchLastSection(True)
        try:
            _hf2 = self.distribution_table.horizontalHeader().font()
            _hf2.setBold(True)
            self.distribution_table.horizontalHeader().setFont(_hf2)
        except Exception:
            pass
        self.distribution_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        vbox_dist.addWidget(self.distribution_table)

        # --- Total by creature (right) ---
        self.monster_totals_group = QGroupBox(self.translator.translate("monster_totals_group_title"))
        vbox_mt = QVBoxLayout(self.monster_totals_group)
        self.monster_totals_table = QTableWidget(0, 5)
        self.monster_totals_table.setHorizontalHeaderLabels(['Creature','Kills','Gold (NPC)','Gold (Market)','% of Loot (NPC)'])
        header = self.monster_totals_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(True)
        try:
            _hf = self.monster_totals_table.horizontalHeader().font()
            _hf.setBold(True)
            self.monster_totals_table.horizontalHeader().setFont(_hf)
        except Exception:
            pass
        self.monster_totals_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        vbox_mt.addWidget(self.monster_totals_table)

        # --- Splitter side-by-side ---
        splitter = QSplitter()
        splitter.addWidget(self.distribution_group)
        splitter.addWidget(self.monster_totals_group)
        splitter.setStretchFactor(0,1)
        splitter.setStretchFactor(1,1)
        self._main_layout.addWidget(splitter)

        # Minimum visible rows (4) for both tables
        try:
            row_h = self.distribution_table.verticalHeader().defaultSectionSize()
        except Exception:
            row_h = 28
        try:
            header_h = self.distribution_table.horizontalHeader().height()
        except Exception:
            header_h = 32
        min_h = int(header_h + row_h * 5 + 12)
        self.distribution_table.setMinimumHeight(min_h)
        self.monster_totals_table.setMinimumHeight(min_h)

class HuntControls(QWidget):
    def __init__(self, translator):
        super().__init__()
        self.translator = translator
        layout = QHBoxLayout(self)
        # AFK time ignore controls
        self.ignore_time_checkbox = QCheckBox('Ignorar tempo AFK')
        self.ignore_gap_spin = QSpinBox()
        self.ignore_gap_spin.setRange(0, 180)
        self.ignore_gap_spin.setValue(5)
        self.archive_btn = QPushButton(self.translator.translate('archive_button'))
        self.archive_btn.setToolTip(self.translator.translate('archive_tooltip'))
        layout.addWidget(self.archive_btn)
        self.open_btn = QPushButton(self.translator.translate('import_button'))
        layout.addWidget(self.open_btn)
        self.refresh_btn = QPushButton(self.translator.translate('reload_button'))
        layout.addWidget(self.refresh_btn)
        self.save_btn = QPushButton(self.translator.translate('save_log_button'))
        layout.addWidget(self.save_btn)
        self.load_preset_btn = QPushButton(self.translator.translate('load_hunt_button'))
        layout.addWidget(self.load_preset_btn)
        preset_layout = QHBoxLayout()
        self.save_preset_btn = QPushButton(self.translator.translate('save_preset_button'))
        self.load_players_preset_btn = QPushButton(self.translator.translate('load_preset_button'))
        preset_layout.addWidget(self.save_preset_btn)
        preset_layout.addWidget(self.load_players_preset_btn)
        layout.addLayout(preset_layout)
        layout.addWidget(self.ignore_time_checkbox)
        layout.addWidget(QLabel('Ignorar intervalos maiores que (min):'))
        layout.addWidget(self.ignore_gap_spin)
        
        layout.addStretch()
        layout.addWidget(QLabel(self.translator.translate('duration_label')))
        self.minutes_input = QLineEdit()
        self.minutes_input.setPlaceholderText(self.translator.translate('manual_time_placeholder'))
        self.minutes_input.setFixedWidth(125)
        layout.addWidget(self.minutes_input)
        self.timer_label = QLabel(self.translator.translate('timer_label', duration='-'))
        layout.addWidget(self.timer_label)

class PlayerTabs(QWidget):
    supplies_changed = pyqtSignal()
    player_tab_changed = pyqtSignal()

    
    def _labels(self, key, default):
        try:
            vals = self.translator.translate(key)
            if isinstance(vals, list):
                return vals
        except Exception:
            pass
        return default
    def __init__(self, default_supplies, translator):
        super().__init__()
        self.default_supplies = default_supplies
        self.translator = translator
        self._layout = QVBoxLayout(self)
        btn_layout = QHBoxLayout()
        self.add_player_btn = QPushButton(self.translator.translate('add_player_button'))
        self.rem_player_btn = QPushButton(self.translator.translate('remove_player_button'))
        self.rename_player_btn = QPushButton(self.translator.translate('rename_player_button'))
        btn_layout.addWidget(self.add_player_btn)
        btn_layout.addWidget(self.rem_player_btn)
        btn_layout.addWidget(self.rename_player_btn)
        self._layout.addLayout(btn_layout)
        self.player_tabs = QTabWidget()
        self._layout.addWidget(self.player_tabs)
        self.rem_player_btn.setEnabled(False)

    def add_player_tab(self, player_name=None, supplies_data=None):
        name = player_name if player_name else f"Player {self.player_tabs.count() + 1}"
        tab = QWidget()
        layout = QVBoxLayout(tab)
        hbtn = QHBoxLayout()
        add_sup = QPushButton(self.translator.translate('add_supply_button'))
        rem_sup = QPushButton(self.translator.translate('remove_supply_button'))
        hbtn.addWidget(add_sup)
        hbtn.addWidget(rem_sup)
        layout.addLayout(hbtn)
        table = QTableWidget(0, 5)
        table.setHorizontalHeaderLabels(self.translator.translate('supplies_table_headers'))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table)
        try:
            table.setEditTriggers(QAbstractItemView.EditTrigger.AllEditTriggers)
            table.cellChanged.connect(lambda r, c, t=table: self.supplies_changed.emit())
        except Exception:
            pass
        try:
            # Allow editing quantities/prices and notify on change
            table.setEditTriggers(QAbstractItemView.EditTrigger.AllEditTriggers)
            table.cellChanged.connect(lambda r, c, t=table: self.supplies_changed.emit())
        except Exception:
            pass
        if supplies_data:
            table.setRowCount(len(supplies_data))
            for i, sup in enumerate(supplies_data):
                name = sup.get('name', '')
                start_q = sup.get('start_qty', sup.get('quantity', 0))
                end_q = sup.get('end_qty', 0)
                price = sup.get('price', 0)
                table.setItem(i, 0, QTableWidgetItem(name))
                table.setItem(i, 1, QTableWidgetItem(str(int(start_q))))
                table.setItem(i, 2, QTableWidgetItem(str(int(end_q))))
                table.setItem(i, 3, QTableWidgetItem(str(int(price))))
        else:
            table.setRowCount(len(self.default_supplies))
            for i, sup in enumerate(self.default_supplies):
                table.setItem(i, 0, QTableWidgetItem(sup['name']))
                table.setItem(i, 1, QTableWidgetItem("0"))
                table.setItem(i, 2, QTableWidgetItem("0"))
                table.setItem(i, 3, QTableWidgetItem(str(int(sup['price']))))
        add_sup.clicked.connect(lambda _, t=table: self._on_add_sup(t))
        rem_sup.clicked.connect(lambda _, t=table: self._on_rem_sup(t))
        table.itemChanged.connect(lambda: self._update_player_total(table))
        self.player_tabs.addTab(tab, name)
        self._update_player_total(table)
        self.rem_player_btn.setEnabled(self.player_tabs.count() > 1)
        self.player_tab_changed.emit()

    def remove_current_player_tab(self):
        idx = self.player_tabs.currentIndex()
        if idx >= 0 and self.player_tabs.count() > 1:
            self.player_tabs.removeTab(idx)
            self.rem_player_btn.setEnabled(self.player_tabs.count() > 1)
            self.player_tab_changed.emit()

    def clear_player_tabs(self):
        while self.player_tabs.count() > 0:
            self.player_tabs.removeTab(0)
        self.rem_player_btn.setEnabled(False)

    def _on_add_sup(self, table):
        r = table.rowCount()
        table.insertRow(r)
        self._update_player_total(table)

    def _on_rem_sup(self, table):
        r = table.currentRow()
        if r >= 0:
            table.removeRow(r)
            self._update_player_total(table)

    def _update_player_total(self, table):
        """Recalcula o custo total (coluna 4) por linha usando (Qtd início - Qtd fim) * Preço."""
        table.blockSignals(True)
        try:
            for r in range(table.rowCount()):
                try:
                    start_item = table.item(r, 1)
                    end_item = table.item(r, 2)
                    price_item = table.item(r, 3)

                    start_str = start_item.text() if start_item else "0"
                    end_str = end_item.text() if end_item else "0"
                    price_str = price_item.text() if price_item else "0"

                    start_q = float(start_str.replace(',', '.'))
                    end_q = float(end_str.replace(',', '.'))
                    used_q = max(start_q - end_q, 0.0)
                    price = float(price_str.replace(',', '.'))

                    cost = used_q * price

                    # garante a coluna de total (índice 4)
                    if table.item(r, 4) is None:
                        table.setItem(r, 4, QTableWidgetItem())

                    display_cost = str(int(cost)) if cost == int(cost) else f"{cost:f}".rstrip('0').rstrip('.')
                    if display_cost in ("-0", ""):
                        display_cost = "0"

                    table.item(r, 4).setText(display_cost)
                except Exception:
                    if table.item(r, 4) is None:
                        table.setItem(r, 4, QTableWidgetItem("0"))
                    else:
                        table.item(r, 4).setText("0")
        finally:
            table.blockSignals(False)

    def update_supplies(self, new_supplies_data):
        for player_name, supplies in new_supplies_data.items():
            if player_name in self.player_tabs:
                tab_widget = self.player_tabs[player_name]
                table = tab_widget.supplies_table
                table.setRowCount(0)
                for item in supplies:
                    row = table.rowCount()
                    table.insertRow(row)
                    table.setItem(row, 0, QTableWidgetItem(item['name']))
                    table.setItem(row, 1, QTableWidgetItem(str(item['amount'])))
                    table.setItem(row, 2, QTableWidgetItem(str(item['price'])))


class ResultsDisplay(QWidget):
    def __init__(self, translator):
        super().__init__()
        self.translator = translator
        self._main_layout = QVBoxLayout(self)

        # resumo (labels)
        summary_layout = QGridLayout()

        summary_layout.addWidget(QLabel(f"<b>{self.translator.translate('gross_loot_label')}</b>"), 0, 0)
        self.gross_value_label = QLabel("0 Gold")
        summary_layout.addWidget(self.gross_value_label, 0, 1)

        summary_layout.addWidget(QLabel(f"<b>{self.translator.translate('supplies_label')}</b>"), 1, 0)
        self.sup_value_label = QLabel("0 Gold")
        summary_layout.addWidget(self.sup_value_label, 1, 1)

        summary_layout.addWidget(QLabel(f"<b>{self.translator.translate('net_profit_label')}</b>"), 2, 0)
        self.net_value_label = QLabel("0 Gold")
        summary_layout.addWidget(self.net_value_label, 2, 1)

        summary_layout.addWidget(QLabel(f"<b>{self.translator.translate('gold_per_hour_label')}</b>"), 3, 0)
        self.gph_value_label = QLabel("0 Gold/h")
        summary_layout.addWidget(self.gph_value_label, 3, 1)

        summary_layout.addWidget(QLabel(f"<b>{self.translator.translate('gross_loot_market_label')}</b>"), 0, 2)
        self.gross_market_value_label = QLabel("0 Gold")
        summary_layout.addWidget(self.gross_market_value_label, 0, 3)

        self.sup_market_value_label = QLabel("0 Gold")
        self.sup_market_value_label.setVisible(False)
        summary_layout.addWidget(self.sup_market_value_label, 1, 3)

        summary_layout.addWidget(QLabel(f"<b>{self.translator.translate('net_profit_market_label')}</b>"), 2, 2)
        self.net_market_value_label = QLabel("0 Gold")
        summary_layout.addWidget(self.net_market_value_label, 2, 3)

        summary_layout.addWidget(QLabel(f"<b>{self.translator.translate('gold_per_hour_market_label')}</b>"), 3, 2)
        self.gph_market_value_label = QLabel("0 Gold/h")
        summary_layout.addWidget(self.gph_market_value_label, 3, 3)

        self._main_layout.addLayout(summary_layout)

        # Totais por criatura
        self.monster_totals_group = QGroupBox(self.translator.translate('monster_totals_group_title'))
        vbox_mt = QVBoxLayout(self.monster_totals_group)
        self.monster_totals_table = QTableWidget(0, 5)
        self.monster_totals_table.setHorizontalHeaderLabels(['Creature','Kills','Gold (NPC)','Gold (Market)','% of Loot (NPC)'])
        header = self.monster_totals_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(True)
        try:
            _hf = self.monster_totals_table.horizontalHeader().font()
            _hf.setBold(True)
            self.monster_totals_table.horizontalHeader().setFont(_hf)
        except Exception:
            pass
        self.monster_totals_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        vbox_mt.addWidget(self.monster_totals_table)
