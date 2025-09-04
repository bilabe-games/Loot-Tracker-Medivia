# main_window.py
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QGridLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QSpinBox, QSplitter, QStatusBar, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget
)
from PyQt6.QtCore import Qt
import os
import glob
import re
from datetime import datetime, timedelta

from config import VERSION, LOG_FILENAME_KEY, STATE_FILE, MEDIVIA_FOLDER_KEY
from ui_components import HuntControls, ResultsDisplay, PlayerTabs
from data_manager import DataManager
from dialogs import (LoadHuntDialog, InputDialogs, ItemEditorDialog, 
                     SaveHuntDialog, ComparisonResultsDialog, SuppliesManagerDialog)
from hunt_logic import HuntCalculator, SaqueParser
from translation import Translator

print("DEBUG: main_window.py está sendo carregado.")
print(f"DEBUG: Caminho de main_window.py: {os.path.abspath(__file__)}")

class MainWindow(QMainWindow):
    def __init__(self, translator):
        super().__init__()
        self.translator = translator
        self.data_dir = os.path.dirname(os.path.abspath(__file__))

        # carrega ou cria o settings.json
        self.data_manager = DataManager(self.data_dir, self.translator)
        self.settings = self.data_manager.load_settings()

        # --- Se ainda não escolheu a pasta, abra o diálogo ONCE ---
        if not self.settings.get("medivia_folder_path"):
            # monta o caminho padrão ~/medivia
            default_medivia = os.path.join(os.path.expanduser("~"), "medivia")
            folder = QFileDialog.getExistingDirectory(
                self,
                "Selecione a Pasta do Medivia",
                default_medivia   # <- aqui
            )
            if folder:
                self.settings["medivia_folder_path"] = folder
                self.data_manager.save_settings(self.settings)
        # ----------------------------------------------------------

        # agora siga com o resto da inicialização...
        self._reload_definitions()
        self.translator = translator
        self.setWindowTitle(self.translator.translate('window_title', version=VERSION))
        self.data_dir = os.path.dirname(os.path.abspath(__file__))
        self.data_manager = DataManager(self.data_dir, self.translator)
        all_definitions = self.data_manager.load_definitions()
        
        self.item_definitions = all_definitions.get('item_definitions', [])
        self.supply_definitions = all_definitions.get('supply_definitions', [])
        self.settings = self.data_manager.load_settings()
        self._reload_definitions()
        self.last_loaded_path = None
        self.current_session = None

        lc = self.data_manager.load_layout()
        self.resize(lc.get('width', 1200), lc.get('height', 850))

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self._create_hunt_tab()
        self._create_analysis_tab()
        self._create_settings_tab()

        if 'splitter' in lc and lc.get('splitter'): self.horizontal_splitter.setSizes(lc['splitter'])
        if 'vertical_splitter' in lc and lc.get('vertical_splitter'): self.vertical_splitter.setSizes(lc['vertical_splitter'])

        self.setStatusBar(QStatusBar())
        self.setStyleSheet("QLabel.positive { color: #28a745; font-weight: bold; } QLabel.negative { color: #dc3545; font-weight: bold; }")
        
        self._connect_signals()
        
        self.player_tabs_widget.add_player_tab(player_name="Jogador 1")
        
        self._try_auto_load_log()
            
        self.tabs.currentChanged.connect(self._on_tab_change)

    def _try_auto_load_log(self):
        log_filename = self.translator.translate(LOG_FILENAME_KEY)
        if log_filename == LOG_FILENAME_KEY:
            log_filename = "Saque.txt"

        # Aqui você já usa o fallback para ~/medivia
        medivia_folder = self.settings.get(
            "medivia_folder_path",
            os.path.join(os.path.expanduser('~'), 'medivia')
        )
        saque_path = os.path.join(medivia_folder, log_filename)

        if os.path.exists(saque_path):
            self.load_hunt_file(saque_path)

    def _create_hunt_tab(self):
        hunt_tab = QWidget()
        hunt_layout = QVBoxLayout(hunt_tab)
        self.tabs.addTab(hunt_tab, self.translator.translate('main_tab_hunt'))
        self.hunt_controls = HuntControls(self.translator)
        hunt_layout.addWidget(self.hunt_controls)
        # Apply settings defaults for AFK gap ignore
        self.hunt_controls.ignore_time_checkbox.setChecked(self.settings.get('ignore_time_gaps_enabled', False))
        self.hunt_controls.ignore_gap_spin.setValue(int(self.settings.get('ignore_time_gap_threshold', 5)))
        self.vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        top_panel_widget = QWidget()
        top_panel_layout = QVBoxLayout(top_panel_widget)
        top_panel_layout.setContentsMargins(0, 0, 0, 0)
        self.horizontal_splitter = QSplitter(Qt.Orientation.Horizontal)
        items_widget = QWidget()
        items_layout = QVBoxLayout(items_widget)
        self.items_table = QTableWidget(0, 6)
        print(f"DEBUG: Tipo de 'loot_table_headers': {type(self.translator.translate('loot_table_headers'))}")
        print(f"DEBUG: Valor de 'loot_table_headers': {self.translator.translate('loot_table_headers')}")
        self.items_table.setHorizontalHeaderLabels(
            self.translator.translate('loot_table_headers')
        )
        self.items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        items_layout.addWidget(self.items_table)
        loot_buttons_layout = QHBoxLayout()
        self.edit_db_item_btn = QPushButton(self.translator.translate('add_edit_db_item_button'))
        self.remove_loot_item_btn = QPushButton(self.translator.translate('remove_loot_item_button'))
        loot_buttons_layout.addWidget(self.edit_db_item_btn)
        loot_buttons_layout.addWidget(self.remove_loot_item_btn)
        items_layout.addLayout(loot_buttons_layout)
        self.horizontal_splitter.addWidget(items_widget)
        # Normalize and reorder default supplies before building UI
        desired_order = ["UH","SD","GFB","Big Mana Potion","Explosion","H-Bolt","H-Arrow","Explosive","HMM","FHMM","RoH","Ring of Purity","Ring of Purity (Minute)","Piercing Arrow","Piercing bolt"]
        price_override = {"Big Mana Potion":850, "Explosion":260, "H-Bolt":55, "H-Arrow":55, "Explosive":55, "XPL":260}
        # rename XPL -> Explosion in definitions
        for sup in self.defs.get('supplies', []):
            if sup.get('name') == 'XPL':
                sup['name'] = 'Explosion'
        # deduplicate by name (keep last)
        merged = {}
        for sup in self.defs.get('supplies', []):
            nm = sup.get('name', '')
            pr = sup.get('price', 0)
            if nm in price_override:
                pr = price_override[nm]
            merged[nm] = {'name': nm, 'price': pr}
        # build ordered list
        ordered = [merged[n] for n in desired_order if n in merged]
        for n,v in merged.items():
            if n not in desired_order:
                ordered.append(v)
        self.defs['supplies'] = ordered
        self.player_tabs_widget = PlayerTabs(self.defs['supplies'], self.translator)
        self.horizontal_splitter.addWidget(self.player_tabs_widget)
        top_panel_layout.addWidget(self.horizontal_splitter)
        self.vertical_splitter.addWidget(top_panel_widget)
        self.results_display = ResultsDisplay(self.translator)
        self.vertical_splitter.addWidget(self.results_display)

        # --- SAFETY: ensure ResultsDisplay exposes required tables ---
        try:
            rd = self.results_display
            if not hasattr(rd, "_main_layout"):
                rd._main_layout = QVBoxLayout(rd)
            created_any = False
            if not hasattr(rd, "distribution_table"):
                rd.distribution_group = QGroupBox(self.translator.translate("distribution_group_title"))
                vbd = QVBoxLayout(rd.distribution_group)
                rd.distribution_table = QTableWidget(0, 5)
                headers = self.translator.translate('distribution_table_headers')
                if not isinstance(headers, list):
                    headers = ['Player','Supplies Cost','Profit Share (NPC)','Receives (NPC)','Receives (Market)']
                rd.distribution_table.setHorizontalHeaderLabels(headers)
                rd.distribution_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
                rd.distribution_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
                vbd.addWidget(rd.distribution_table)
                created_any = True
            if not hasattr(rd, "monster_totals_table"):
                rd.monster_totals_group = QGroupBox(self.translator.translate("monster_totals_group_title"))
                vbm = QVBoxLayout(rd.monster_totals_group)
                rd.monster_totals_table = QTableWidget(0, 2)
                headers2 = self.translator.translate('monster_totals_headers')
                if not isinstance(headers2, list):
                    headers2 = ['Creature','Total (NPC)']
                rd.monster_totals_table.setHorizontalHeaderLabels(headers2)
                rd.monster_totals_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
                rd.monster_totals_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
                vbm.addWidget(rd.monster_totals_table)
                created_any = True
            if created_any:
                splitter = QSplitter()
                splitter.addWidget(rd.distribution_group)
                splitter.addWidget(rd.monster_totals_group)
                splitter.setSizes([700, 300])
                rd._main_layout.addWidget(splitter)
        except Exception as _e:
            pass

        hunt_layout.addWidget(self.vertical_splitter)

    def _create_analysis_tab(self):
        self.analysis_tab = QWidget()
        analysis_layout = QVBoxLayout(self.analysis_tab)
        #self.tabs.addTab(self.analysis_tab, self.translator.translate('main_tab_analysis'))
        top_button_layout = QHBoxLayout()
        self.compare_hunts_btn = QPushButton(self.translator.translate('analysis_tab_compare_button'))
        refresh_btn = QPushButton(self.translator.translate('reload_button'))
        self.load_log_file_btn = QPushButton("Carregar e Processar Log (.txt)")
        top_button_layout.addWidget(self.load_log_file_btn)
        top_button_layout.addWidget(self.compare_hunts_btn)
        top_button_layout.addStretch()
        top_button_layout.addWidget(refresh_btn)
        analysis_layout.addLayout(top_button_layout)
        refresh_btn.clicked.connect(self._populate_analysis_list)
        analysis_splitter = QSplitter(Qt.Orientation.Horizontal)
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        self.analysis_hunts_table = QTableWidget()
        self.analysis_hunts_table.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        self.analysis_hunts_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.analysis_hunts_table.setColumnCount(4)
        self.analysis_hunts_table.setHorizontalHeaderLabels(["Nome da Caçada", "Data", "Lucro Líquido", "Personagem"])
        self.analysis_hunts_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.analysis_hunts_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.analysis_hunts_table.setSortingEnabled(True)
        left_layout.addWidget(self.analysis_hunts_table)
        analysis_splitter.addWidget(left_panel)
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        details_area = QGroupBox("Detalhes da Caçada Selecionada")
        details_layout = QVBoxLayout(details_area)
        self.analysis_details_summary = QLabel("Selecione uma caçada na lista para ver os detalhes.")
        self.analysis_details_summary.setWordWrap(True)
        self.analysis_details_summary.setAlignment(Qt.AlignmentFlag.AlignTop)
        details_layout.addWidget(self.analysis_details_summary)
        self.analysis_loot_table = QTableWidget()
        self.analysis_loot_table.setColumnCount(4)
        self.analysis_loot_table.setHorizontalHeaderLabels(
            self.translator.translate('loot_table_headers')[:4]
        )
        details_layout.addWidget(self.analysis_loot_table)
        self.analysis_kills_table = QTableWidget()
        self.analysis_kills_table.setColumnCount(2)
        self.analysis_kills_table.setHorizontalHeaderLabels(
            self.translator.translate('analysis_tab_kills_table_headers')
        )
        self.analysis_kills_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        details_layout.addWidget(self.analysis_kills_table)
        right_layout.addWidget(details_area)
        analysis_splitter.addWidget(right_panel)
        analysis_splitter.setSizes([450, 550])
        analysis_layout.addWidget(analysis_splitter)

    def _create_settings_tab(self):
        self.settings_tab = QWidget()
        settings_layout = QVBoxLayout(self.settings_tab)
        self.tabs.addTab(self.settings_tab, self.translator.translate('main_tab_settings'))
        
        general_group = QGroupBox("Geral")
        general_layout = QGridLayout(general_group)
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["en_US", "pt_BR", "pl_PL"])
        self.lang_combo.setCurrentText(self.settings.get('language', 'pt_BR'))
        self.set_medivia_folder_btn = QPushButton(self.translator.translate("settings_define_medivia_folder"))
        self.medivia_folder_label = QLabel(self.settings.get("medivia_folder_path", "Não definida"))
        self.medivia_folder_label.setWordWrap(True)
        
        self.manage_supplies_btn = QPushButton(self.translator.translate("settings_supplies_label"))

        general_layout.addWidget(QLabel(self.translator.translate('settings_language_label')), 0, 0)
        general_layout.addWidget(self.lang_combo, 0, 1)
        general_layout.addWidget(self.set_medivia_folder_btn, 1, 0)
        general_layout.addWidget(self.medivia_folder_label, 1, 1)
        general_layout.addWidget(self.manage_supplies_btn, 2, 0, 1, 2)
        general_layout.addWidget(QLabel('Ignorar tempo AFK (padrão):'), 3, 0)
        self.ignore_time_default = QCheckBox()
        self.ignore_time_default.setChecked(self.settings.get('ignore_time_gaps_enabled', False))
        general_layout.addWidget(self.ignore_time_default, 3, 1)
        general_layout.addWidget(QLabel('Limite para ignorar intervalos (min):'), 4, 0)
        self.ignore_time_default_spin = QSpinBox()
        self.ignore_time_default_spin.setRange(0,180)
        self.ignore_time_default_spin.setValue(int(self.settings.get('ignore_time_gap_threshold', 5)))
        general_layout.addWidget(self.ignore_time_default_spin, 4, 1)
        settings_layout.addWidget(general_group)

        ignored_items_group = QGroupBox(self.translator.translate('settings_ignored_items_label'))
        ignored_items_layout = QVBoxLayout(ignored_items_group)
        self.ignored_items_text = QPlainTextEdit()
        self.ignored_items_text.setPlainText("\n".join(self.settings.get("ignored_items", [])))
        ignored_items_layout.addWidget(self.ignored_items_text)
        settings_layout.addWidget(ignored_items_group)
        ignored_creatures_group = QGroupBox(self.translator.translate('settings_ignored_monsters_label'))
        ignored_creatures_layout = QVBoxLayout(ignored_creatures_group)
        self.ignored_creatures_text = QPlainTextEdit()
        self.ignored_creatures_text.setPlainText("\n".join(self.settings.get("ignored_creatures", [])))
        ignored_creatures_layout.addWidget(self.ignored_creatures_text)
        settings_layout.addWidget(ignored_creatures_group)
        settings_layout.addStretch()
        self.save_settings_btn = QPushButton(self.translator.translate('settings_save_button'))
        settings_layout.addWidget(self.save_settings_btn)

    def _connect_signals(self):
        self.hunt_controls.open_btn.clicked.connect(self.handle_open)
        self.hunt_controls.refresh_btn.clicked.connect(self.handle_refresh)
        self.hunt_controls.save_btn.clicked.connect(self.handle_save)
        self.hunt_controls.load_preset_btn.clicked.connect(self.load_previous_hunt)
        self.hunt_controls.minutes_input.textChanged.connect(self._recompute_results)
        self.hunt_controls.ignore_time_checkbox.stateChanged.connect(self._on_afk_controls_changed)
        self.hunt_controls.ignore_gap_spin.valueChanged.connect(self._on_afk_controls_changed)
        self.hunt_controls.save_preset_btn.clicked.connect(self.handle_save_preset)
        self.hunt_controls.load_players_preset_btn.clicked.connect(self.handle_load_preset)
        self.hunt_controls.archive_btn.clicked.connect(self.on_archive_saque)
        self.edit_db_item_btn.clicked.connect(self.handle_edit_db_item)
        self.remove_loot_item_btn.clicked.connect(self.handle_remove_loot_item)
        self.items_table.itemChanged.connect(self._recompute_results)
        self.player_tabs_widget.add_player_btn.clicked.connect(self.handle_add_player_with_prompt)
        self.player_tabs_widget.rem_player_btn.clicked.connect(self.remove_player)
        self.player_tabs_widget.rename_player_btn.clicked.connect(self.handle_rename_player)
        self.player_tabs_widget.player_tab_changed.connect(self._recompute_results)
        try:
            self.player_tabs_widget.supplies_changed.connect(self._recompute_results)
        except Exception:
            pass
        self.save_settings_btn.clicked.connect(self.handle_save_settings)
        self.set_medivia_folder_btn.clicked.connect(self.handle_set_medivia_folder)
        self.compare_hunts_btn.clicked.connect(self.handle_compare_hunts)
        self.analysis_hunts_table.itemSelectionChanged.connect(self._display_selected_hunt_details)
        self.load_log_file_btn.clicked.connect(self.handle_load_and_process_log)
        
        self.manage_supplies_btn.clicked.connect(self.handle_manage_supplies)

    def handle_manage_supplies(self):
        current_supplies = self.data_manager.load_definitions().get('supplies', [])
        dialog = SuppliesManagerDialog(current_supplies, self.data_manager, self)
        if dialog.exec():
            self.statusBar().showMessage("Lista de suprimentos padrão foi salva com sucesso.", 3000)
            self._reload_definitions()
            if hasattr(self, 'results_display_widget'):
                self.results_display.update_supplies(self.defs['supplies'])

    def handle_set_medivia_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Selecione a Pasta do Medivia")
        if folder_path:
            self.settings['medivia_folder_path'] = folder_path
            self.medivia_folder_label.setText(folder_path)
            self.statusBar().showMessage("Pasta Medivia definida. Clique em 'Salvar Configurações' para aplicar.", 5000)

    def _reload_definitions(self):
        self.defs = self.data_manager.load_definitions()
        self.stackable_items = {item['name'].lower() for item in self.defs['items'] if item.get('stackable')}

    def _on_afk_controls_changed(self, *args):
        """Handle AFK controls toggled/changed"""
        try:
            if hasattr(self, 'current_session'):
                self._update_timer(self.current_session or {})
        except Exception:
            pass
        try:
            self._recompute_results()
        except Exception:
            pass

    def _recompute_results(self):
        HuntCalculator.compute_results(
            main_window=self,
            items_table=self.items_table,
            player_tabs=self.player_tabs_widget.player_tabs,
            minutes_input=self.hunt_controls.minutes_input,
            results_display=self.results_display,
            distribution_table=self.results_display.distribution_table
        )
        # Atualiza tabela de totais por criatura
        try:
            sess = (self.current_session or {})
            mv_npc = dict(sess.get('monster_values', {}))
            mv_market = dict(sess.get('monster_values_market', {}))
            kills = dict(sess.get('kill_counts', {}))
            tbl = self.results_display.monster_totals_table
            if tbl is not None:
                total_npc_sum = sum(mv_npc.values()) or 1
                creatures = sorted(set(mv_npc.keys()) | set(mv_market.keys()) | set(kills.keys()))
                tbl.setRowCount(0)
                for i, creature in enumerate(creatures):
                    npc_total = int(mv_npc.get(creature, 0))
                    market_total = int(mv_market.get(creature, 0))
                    kcount = int(kills.get(creature, 0))
                    pct = (npc_total / total_npc_sum) * 100.0
                    tbl.insertRow(i)
                    it0 = QTableWidgetItem(creature)
                    it1 = QTableWidgetItem(str(kcount))
                    it2 = QTableWidgetItem(str(npc_total))
                    it3 = QTableWidgetItem(str(market_total))
                    it4 = QTableWidgetItem(f"{pct:.1f}%")
                    # align numeric to right
                    it1.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    it2.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    it3.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    it4.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    tbl.setItem(i, 0, it0)
                    tbl.setItem(i, 1, it1)
                    tbl.setItem(i, 2, it2)
                    tbl.setItem(i, 3, it3)
                    tbl.setItem(i, 4, it4)
        except Exception as _e:
            pass

    def closeEvent(self, e):
        self.data_manager.save_layout(self.width(), self.height(),
                                      self.horizontal_splitter.sizes(),
                                      self.vertical_splitter.sizes())
        super().closeEvent(e)

    def load_hunt_file(self, path):
        self.last_loaded_path = path
        ignored_items = [s.lower().strip() for s in self.settings.get("ignored_items", [])]
        ignored_creatures = [s.lower().strip() for s in self.settings.get("ignored_creatures", [])]
        sess = SaqueParser.parse_saque(path, self.defs['items'], ignored_items, ignored_creatures)
        self.current_session = sess
        self._fill_items_table(sess)
        self._update_timer(sess)
        self._recompute_results()
        self.update_kill_counts_display(sess.get('kill_counts', {}))

    def update_kill_counts_display(self, kill_counts):
        if hasattr(self, 'analysis_kills_table'):
            self.analysis_kills_table.setRowCount(0)
            self.analysis_kills_table.setSortingEnabled(False)
            self.analysis_kills_table.setRowCount(len(kill_counts))
            for i, (monster, count) in enumerate(sorted(kill_counts.items())):
                self.analysis_kills_table.setItem(i, 0, QTableWidgetItem(monster.title()))
                self.analysis_kills_table.setItem(i, 1, QTableWidgetItem(str(count)))
            self.analysis_kills_table.setSortingEnabled(True)

    def _fill_items_table(self, sess):
        drops = sess.get('drops', {})
        self.items_table.blockSignals(True)
        self.items_table.setRowCount(0)
        self.items_table.setRowCount(len(drops))
        for r, (n, q) in enumerate(sorted(drops.items())):
            npc_price = HuntCalculator.get_npc_price_only(n, self.defs['items'])
            market_price = HuntCalculator.get_market_price_preferentially(n, self.defs['items'])
            
            self.items_table.setItem(r, 0, QTableWidgetItem(n))
            self.items_table.setItem(r, 1, QTableWidgetItem(str(q)))
            
            # --- INÍCIO DA ALTERAÇÃO (ORDEM DAS COLUNAS) ---
            self.items_table.setItem(r, 2, QTableWidgetItem(str(int(npc_price))))      # Col 3: Preço NPC
            self.items_table.setItem(r, 3, QTableWidgetItem(str(int(market_price))))   # Col 4: Preço Market
            self.items_table.setItem(r, 4, QTableWidgetItem(str(int(q * npc_price))))  # Col 5: Total NPC
            self.items_table.setItem(r, 5, QTableWidgetItem(str(int(q * market_price))))# Col 6: Total Market
            # --- FIM DA ALTERAÇÃO ---
            
        self.items_table.blockSignals(False)
        self._recompute_results()

    def _update_timer(self, sess):
        from datetime import timedelta
        try:
            start_str = sess.get('timestamp_start')
            end_str = sess.get('timestamp_end')
            if not start_str:
                self.hunt_controls.timer_label.setText(self.translator.translate('timer_label', duration="-"))
                return
            start = datetime.fromisoformat(start_str)
            end = datetime.fromisoformat(end_str) if end_str and end_str != start_str else datetime.now()
            if end < start:
                end += timedelta(days=1)

            duration_seconds = int((end - start).total_seconds())

            # If AFK ignore is enabled and we have event_times, collapse large gaps
            if getattr(self.hunt_controls, 'ignore_time_checkbox', None) and self.hunt_controls.ignore_time_checkbox.isChecked():
                threshold = int(self.hunt_controls.ignore_gap_spin.value())
                etimes = sess.get('event_times', [])
                if etimes:
                    dtimes = [datetime.fromisoformat(t) for t in etimes]
                    dtimes.sort()
                    effective = 0
                    if dtimes:
                        # count at least 60 seconds for the first event
                        last = dtimes[0]
                        effective = 60
                        for t in dtimes[1:]:
                            gap = (t - last).total_seconds()
                            gap_min = gap / 60.0
                            if gap_min > threshold:
                                effective += 60  # collapse to 1 minute
                            else:
                                effective += int(gap)
                            last = t
                    duration_seconds = max(effective, 60)

            hours, remainder = divmod(duration_seconds, 3600)
            minutes, seconds = divmod(remainder, 60)
            duration_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            self.hunt_controls.timer_label.setText(self.translator.translate('timer_label', duration=duration_str))
        except (ValueError, TypeError):
            self.hunt_controls.timer_label.setText(self.translator.translate('timer_label', duration="N/A"))

    def _on_tab_change(self, index):
        tab_key = self.translator.translate('main_tab_analysis')
        if self.tabs.tabText(index) == tab_key:
            self._populate_analysis_list()
    
    def handle_save_settings(self):
        # Persist base settings
        self.settings['language'] = self.lang_combo.currentText()
        self.settings['ignored_items'] = [line.strip().lower() for line in self.ignored_items_text.toPlainText().split('\n') if line.strip()]
        self.settings['ignored_creatures'] = [line.strip().lower() for line in self.ignored_creatures_text.toPlainText().split('\n') if line.strip()]

        # AFK ignore defaults
        self.settings['ignore_time_gaps_enabled'] = bool(self.ignore_time_default.isChecked())
        self.settings['ignore_time_gap_threshold'] = int(self.ignore_time_default_spin.value())

        # Save
        self.data_manager.save_settings(self.settings)
        self.statusBar().showMessage(self.translator.translate('settings_saved_info'), 3000)

        # Apply immediately to controls
        self.hunt_controls.ignore_time_checkbox.setChecked(self.settings.get('ignore_time_gaps_enabled', False))
        self.hunt_controls.ignore_gap_spin.setValue(int(self.settings.get('ignore_time_gap_threshold', 5)))

        QMessageBox.information(self, 'Restart Required', 'Language changes will take effect after restarting the application.')
        self.handle_refresh()
    def _populate_analysis_list(self):
        history = self.data_manager.load_hunt_history()
        self.analysis_hunts_table.setRowCount(0)
        self.analysis_hunts_table.setSortingEnabled(False)
        for record in history:
            row_position = self.analysis_hunts_table.rowCount()
            self.analysis_hunts_table.insertRow(row_position)
            hunt_name = record.get('hunt_name', 'Caçada sem nome')
            try:
                timestamp_str = record.get('timestamp')
                timestamp = datetime.fromisoformat(timestamp_str).strftime('%d/%m/%Y %H:%M') if timestamp_str and isinstance(timestamp_str, str) else "Data inválida"
            except (ValueError, TypeError):
                timestamp = "Data inválida"
            net_profit = record.get('results', {}).get('net', 0)
            char_profile = record.get('character_profile', {})
            char_info = f"{char_profile.get('name', 'N/A')} (Lvl: {char_profile.get('level', 'N/A')})"
            name_item = QTableWidgetItem(hunt_name)
            name_item.setData(Qt.ItemDataRole.UserRole, record)
            self.analysis_hunts_table.setItem(row_position, 0, name_item)
            self.analysis_hunts_table.setItem(row_position, 1, QTableWidgetItem(timestamp))
            profit_item = QTableWidgetItem(f"{int(net_profit)}")
            profit_item.setData(Qt.ItemDataRole.DisplayRole, net_profit)
            self.analysis_hunts_table.setItem(row_position, 2, profit_item)
            self.analysis_hunts_table.setItem(row_position, 3, QTableWidgetItem(char_info))
        self.analysis_hunts_table.setSortingEnabled(True)

    def _display_selected_hunt_details(self):
        selected_rows = self.analysis_hunts_table.selectionModel().selectedRows()
        if not selected_rows:
            self.analysis_details_summary.setText("Selecione uma caçada na lista para ver os detalhes.")
            self.analysis_loot_table.setRowCount(0)
            self.analysis_kills_table.setRowCount(0)
            return
        if len(selected_rows) > 1:
            self.analysis_details_summary.setText(f"{len(selected_rows)} caçadas selecionadas. Use o botão 'Comparar Hunts' para ver os dados agregados.")
            self.analysis_loot_table.setRowCount(0)
            self.analysis_kills_table.setRowCount(0)
            return
            
        selected_record = self.analysis_hunts_table.item(selected_rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
        
        # --- INÍCIO DA ALTERAÇÃO (DETALHES DA CAÇADA) ---
        results = selected_record.get('results', {})
        profile = selected_record.get('character_profile', {})

        # Obter valores de NPC (com fallback para registros antigos)
        gross_npc = int(results.get('gross', 0))
        net_npc = int(results.get('net', 0))
        gph_npc = int(results.get('gold_per_hour', 0))

        # Obter valores de Market (com fallback para registros antigos)
        gross_market = int(results.get('gross_market', 0))
        net_market = int(results.get('net_market', 0))
        gph_market = int(results.get('gold_per_hour_market', 0))

        summary_text = (
            f"<b>Loot Bruto (NPC):</b> {gross_npc:,} Gold<br/>"
            f"<b>Loot Bruto (Market):</b> {gross_market:,} Gold<br/><br/>"
            f"<b>Lucro Líquido (NPC):</b> {net_npc:,} Gold<br/>"
            f"<b>Lucro Líquido (Market):</b> {net_market:,} Gold<br/><br/>"
            f"<b>Gold/h (NPC):</b> {gph_npc:,} Gold/h<br/>"
            f"<b>Gold/h (Market):</b> {gph_market:,} Gold/h<hr>"
            f"<b>Personagem:</b> {profile.get('name', 'N/A')}<br/>"
            f"<b>Vocação:</b> {profile.get('vocation', 'N/A')}<br/>"
            f"<b>Level:</b> {profile.get('level', 'N/A')}<br/>"
            f"<b>Skills:</b> {profile.get('skills', 'N/A')} (ML: {profile.get('ml', 'N/A')})"
        )
        self.analysis_details_summary.setText(summary_text)
        # --- FIM DA ALTERAÇÃO ---

        self.analysis_loot_table.setRowCount(0)
        loot_drops = selected_record.get('session', {}).get('drops', {})
        for item_name, qty in sorted(loot_drops.items()):
            row_pos = self.analysis_loot_table.rowCount()
            self.analysis_loot_table.insertRow(row_pos)
            price = HuntCalculator.get_market_price_preferentially(item_name, self.defs['items'])
            self.analysis_loot_table.setItem(row_pos, 0, QTableWidgetItem(item_name))
            self.analysis_loot_table.setItem(row_pos, 1, QTableWidgetItem(str(qty)))
            self.analysis_loot_table.setItem(row_pos, 2, QTableWidgetItem(str(int(price))))
            self.analysis_loot_table.setItem(row_pos, 3, QTableWidgetItem(str(int(price * qty))))
            
        kill_counts = selected_record.get('session', {}).get('kill_counts', {})
        self.analysis_kills_table.setRowCount(0)
        self.analysis_kills_table.setSortingEnabled(False)
        for monster, count in sorted(kill_counts.items()):
            row_pos = self.analysis_kills_table.rowCount()
            self.analysis_kills_table.insertRow(row_pos)
            self.analysis_kills_table.setItem(row_pos, 0, QTableWidgetItem(monster.title()))
            self.analysis_kills_table.setItem(row_pos, 1, QTableWidgetItem(str(count)))
        self.analysis_kills_table.setSortingEnabled(True)

    def handle_compare_hunts(self):
        selected_rows = self.analysis_hunts_table.selectionModel().selectedRows()
        if len(selected_rows) < 2:
            QMessageBox.information(self, "Comparação de Hunts", "Por favor, selecione pelo menos duas caçadas para comparar.")
            return
        total_hunts, total_gross, total_net, total_gph = len(selected_rows), 0, 0, 0
        combined_loot = {}
        for index in selected_rows:
            record = self.analysis_hunts_table.item(index.row(), 0).data(Qt.ItemDataRole.UserRole)
            results = record.get('results', {})
            total_gross += results.get('gross', 0)
            total_net += results.get('net', 0)
            total_gph += results.get('gold_per_hour', 0)
            for item, qty in record.get('session', {}).get('drops', {}).items():
                combined_loot[item] = combined_loot.get(item, 0) + qty
        comparison_data = {
            'total_hunts': total_hunts, 'total_gross': total_gross, 'total_net': total_net,
            'avg_net_profit': total_net / total_hunts, 'avg_gph': total_gph / total_hunts,
            'combined_loot': combined_loot, 'item_definitions': self.defs['items']
        }
        dialog = ComparisonResultsDialog(comparison_data, self.translator, self)
        dialog.exec()

    def handle_refresh(self):
        if self.last_loaded_path and os.path.exists(self.last_loaded_path):
            self.load_hunt_file(self.last_loaded_path)
            self.statusBar().showMessage(self.translator.translate('msg_log_reloaded'), 2000)
        else:
            self.statusBar().showMessage(self.translator.translate('msg_no_log_to_reload'), 3000)
            
    def handle_add_player_with_prompt(self):
        name, ok = InputDialogs.get_text(self, self.translator.translate('add_player_button'), "Nome do jogador:")
        if ok: self.player_tabs_widget.add_player_tab(player_name=name.strip() or None)

    def remove_player(self):
        self.player_tabs_widget.remove_current_player_tab()

    def handle_rename_player(self):
        idx = self.player_tabs_widget.player_tabs.currentIndex()
        if idx != -1:
            current_name = self.player_tabs_widget.player_tabs.tabText(idx)
            new_name, ok = InputDialogs.get_text(self, self.translator.translate('rename_player_button'), "Novo nome:", default_text=current_name)
            if ok and new_name.strip():
                self.player_tabs_widget.player_tabs.setTabText(idx, new_name.strip())
                self._recompute_results()

    def handle_open(self):
        filter_text = f"{self.translator.translate('text_files_filter')} (*.txt)"
        medivia_folder = self.settings.get("medivia_folder_path", os.path.expanduser('~'))
        p, _ = QFileDialog.getOpenFileName(self, self.translator.translate('import_button'), medivia_folder, filter_text)
        if p:
            self.load_hunt_file(p)

    def handle_remove_loot_item(self):
        current_row = self.items_table.currentRow()
        if current_row < 0:
            self.statusBar().showMessage(self.translator.translate('msg_select_item_to_remove'), 3000)
            return
        item_name = self.items_table.item(current_row, 0).text()
        self.items_table.removeRow(current_row)
        if self.current_session and item_name in self.current_session['drops']:
            del self.current_session['drops'][item_name]
        self._recompute_results()
        self.statusBar().showMessage(self.translator.translate('msg_item_removed', item_name=item_name), 2000)

    def handle_edit_db_item(self):
        current_row = self.items_table.currentRow()
        if current_row < 0:
            self.statusBar().showMessage(self.translator.translate('msg_select_item_to_edit'), 3000)
            return
        item_name = self.items_table.item(current_row, 0).text()
        item_data = next((item for item in self.defs['items'] if item['name'].lower() == item_name.lower()), None)
        if not item_data: item_data = {'name': item_name}
        dialog = ItemEditorDialog(item_data, self.translator, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_data = dialog.get_data()
            existing_item = next((item for item in self.defs['items'] if item['name'].lower() == new_data['name'].lower()), None)
            if existing_item:
                existing_item.update(new_data)
            else:
                self.defs['items'].append(new_data)
            self.data_manager.save_definitions(self.defs)
            self._reload_definitions()
            if self.current_session:
                self._fill_items_table(self.current_session)
                self._recompute_results()

    def handle_save(self):
        if not self.current_session or not self.current_session.get('drops'):
            self.statusBar().showMessage(self.translator.translate('msg_no_session_to_save'), 3000)
            return
        default_hunt_name = f"Caçada de {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        dialog = SaveHuntDialog(self.translator, self, default_name=default_hunt_name)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            hunt_details = dialog.get_data()
            if not hunt_details['hunt_name']:
                self.statusBar().showMessage('Salvamento cancelado: Nome da caçada é obrigatório.', 3000)
                return
            record_data = self._build_record_data()
            record_data.update(hunt_details)
            self.data_manager.save_hunt_record(record_data)
            self.statusBar().showMessage(self.translator.translate('msg_hunt_saved'), 3000)
        else:
            self.statusBar().showMessage(self.translator.translate('msg_save_cancelled'), 2000)

    def _build_record_data(self):
        # --- INÍCIO DA ALTERAÇÃO (SALVAR DADOS DE MARKET) ---
        gross_text = self.results_display.gross_value_label.text().split(' ')[0].replace(',', '')
        net_text = self.results_display.net_value_label.text().split(' ')[0].replace(',', '')
        gph_text = self.results_display.gph_value_label.text().split(' ')[0].replace(',', '')
        
        gross_market_text = self.results_display.gross_market_value_label.text().split(' ')[0].replace(',', '')
        net_market_text = self.results_display.net_market_value_label.text().split(' ')[0].replace(',', '')
        gph_market_text = self.results_display.gph_market_value_label.text().split(' ')[0].replace(',', '')

        results_data = {
            'gross': float(gross_text),
            'net': float(net_text),
            'gold_per_hour': float(gph_text),
            'gross_market': float(gross_market_text),
            'net_market': float(net_market_text),
            'gold_per_hour_market': float(gph_market_text),
        }

        rec = {
            'timestamp': datetime.now().isoformat(),
            'session': self.current_session,
            'results': results_data
        }
        # --- FIM DA ALTERAÇÃO ---

        player_supplies_data = {}
        tabs = self.player_tabs_widget.player_tabs
        for i in range(tabs.count()):
            player_name = tabs.tabText(i)
            player_widget = tabs.widget(i)
            player_table = player_widget.findChild(QTableWidget)
            if player_table:
                supplies = []
                for r in range(player_table.rowCount()):
                    try:
                        name_item = player_table.item(r, 0).text()
                        qty_item = player_table.item(r, 1).text()
                        price_item = player_table.item(r, 2).text()
                        if name_item and qty_item and price_item:
                            supplies.append({'name': name_item, 'quantity': float(qty_item), 'price': float(price_item)})
                    except (ValueError, AttributeError):
                        continue
                player_supplies_data[player_name] = supplies
        rec['player_supplies'] = player_supplies_data
        return rec

    def handle_save_preset(self):
        preset_name, ok = InputDialogs.get_text(self, "Salvar Predefinição", "Nome da predefinição:")
        if not ok or not preset_name.strip(): return
        record_data = self._build_record_data()
        self.data_manager.save_player_preset(preset_name.strip(), record_data.get('player_supplies', {}))
        self.statusBar().showMessage(f"Predefinição '{preset_name.strip()}' salva.", 3000)

    def handle_load_preset(self):
        presets = self.data_manager.load_player_presets()
        if not presets:
            self.statusBar().showMessage("Nenhuma predefinição encontrada.", 3000)
            return
        preset_name, ok = InputDialogs.get_item(self, "Carregar Predefinição", "Selecione a predefinição:", list(presets.keys()))
        if ok and preset_name:
            self._load_player_data_into_ui(presets[preset_name])
            self.statusBar().showMessage(f"Predefinição '{preset_name}' carregada.", 3000)

    def _load_player_data_into_ui(self, player_supplies_data):
        self.player_tabs_widget.clear_player_tabs()
        if player_supplies_data:
            for player_name, supplies in player_supplies_data.items():
                self.player_tabs_widget.add_player_tab(player_name=player_name, supplies_data=supplies)
        else:
            self.player_tabs_widget.add_player_tab()

    def load_previous_hunt(self):
        dialog = LoadHuntDialog(self.translator, self, history_file=os.path.join(self.data_dir, STATE_FILE))
        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected_hunt = dialog.get_selected_hunt()
            if selected_hunt:
                self.current_session = selected_hunt.get('session', {})
                self._fill_items_table(self.current_session)
                self._update_timer(self.current_session)
                self._load_player_data_into_ui(selected_hunt.get('player_supplies', {}))
                self.statusBar().showMessage(self.translator.translate('msg_hunt_loaded'), 3000)

    def on_archive_saque(self):
        medivia_dir = self.settings.get("medivia_folder_path", os.path.join(os.path.expanduser('~'), 'medivia'))
        log_filename = self.translator.translate(LOG_FILENAME_KEY) if self.translator.translate(LOG_FILENAME_KEY) != LOG_FILENAME_KEY else "Saque.txt"
        old_file = os.path.join(medivia_dir, log_filename)
        if not os.path.exists(old_file):
            self.statusBar().showMessage(f'Nenhum arquivo {log_filename} encontrado.', 5000)
            return
        pattern = os.path.join(medivia_dir, 'Hunt *.txt')
        existing = glob.glob(pattern)
        max_idx = 0
        for path in existing:
            base = os.path.basename(path)
            m = re.match(r'Hunt (\d+)', base)
            if m: max_idx = max(max_idx, int(m.group(1)))
        new_idx = max_idx + 1
        date_str = datetime.now().strftime('%d-%m-%Y')
        new_name = f'Hunt {new_idx} - {date_str}.txt'
        new_path = os.path.join(medivia_dir, new_name)
        try:
            os.rename(old_file, new_path)
            with open(old_file, 'w', encoding='utf-8') as f: f.write('')
            self.items_table.setRowCount(0)
            self.current_session = None
            self._recompute_results()
            self.hunt_controls.timer_label.setText("Duração: 00:00:00")
            self.statusBar().showMessage(f'Arquivo arquivado como: {new_name}', 5000)
        except OSError as e:
            self.statusBar().showMessage(f'Erro ao arquivar: {e}', 5000)

    def handle_load_and_process_log(self):
        file_dialog = QFileDialog(self)
        file_dialog.setWindowTitle("Selecionar Arquivo de Log do Medivia (.txt)")
        file_dialog.setNameFilter("Arquivos de Texto (*.txt);;Todos os Arquivos (*.*)")
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        
        medivia_dir = self.settings.get(MEDIVIA_FOLDER_KEY, os.path.expanduser('~')) # Usa o caminho salvo nas configurações
        if os.path.exists(medivia_dir):
            file_dialog.setDirectory(medivia_dir)

        if file_dialog.exec() == QFileDialog.DialogCode.Accepted:
            selected_file = file_dialog.selectedFiles()[0]
            try:
                with open(selected_file, 'r', encoding='utf-8') as f:
                    log_content = f.read()
                parsed_loot, start_time, end_time = SaqueParser.parse_saque_log(log_content, self.item_definitions)
                if not parsed_loot:
                    QMessageBox.warning(self, "Sem Loot", "Nenhum loot detectado no arquivo de log.")
                    return
                QMessageBox.information(self, "Em Desenvolvimento", "Funcionalidade de processamento de log em lote ainda está em desenvolvimento.")

            except Exception as e:
                QMessageBox.critical(self, "Erro ao Processar Log", f"Ocorreu um erro ao processar o arquivo de log: {e}")
                self.statusBar().showMessage(f"Erro ao processar log: {e}", 5000)