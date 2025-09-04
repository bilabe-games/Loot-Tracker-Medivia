# hunt_logic.py
from datetime import datetime, timedelta
import re
from PyQt6.QtWidgets import QTableWidgetItem, QTableWidget
from PyQt6.QtCore import Qt
from collections import defaultdict
from pluralization import *
import os

print("DEBUG: hunt_logic.py está sendo carregado.") 
print(f"DEBUG: Caminho de hunt_logic.py: {os.path.abspath(__file__)}")


class SaqueParser:
    @staticmethod
    def get_normalized_item_name(raw_name, item_definitions):
        known_items = {item['name'].lower() for item in item_definitions}
        normalized_raw = raw_name.strip().lower()

        if normalized_raw in known_items:
            return normalized_raw

        words = normalized_raw.split()
        if len(words) > 1:
            for i in range(len(words)):
                singular_word = singularize(words[i])
                if singular_word != words[i]:
                    potential_name_list = words[:i] + [singular_word] + words[i+1:]
                    potential_name = " ".join(potential_name_list)
                    if potential_name in known_items:
                        return potential_name

        singular_guess = singularize(normalized_raw)
        if singular_guess in known_items:
            return singular_guess

        return singular_guess

    @staticmethod
    def parse_saque_log(log_content, item_definitions):
        loot_data = defaultdict(int)
        start_time = None
        end_time = None
        loot_pattern = re.compile(
            r'^(?P<time>\d{2}:\d{2}) Loot of (?P<monster>.+?): (?P<items>.+?)\.\r?\n'
            r'(?P<bag_content>(?P=time) Content of a bag within the corpse of (?P<bag_monster>.+?): (?P<bag_items>.+?)\.)?',
            re.MULTILINE
        )
        lines = log_content.splitlines()
        for i, line in enumerate(lines):
            time_match = re.match(r'^(\d{2}:\d{2})', line)
            if time_match:
                try:
                    current_time_str = time_match.group(1)
                    parsed_time = datetime.strptime(current_time_str, '%H:%M').time()
                    current_day = datetime.now().date()
                    full_datetime = datetime.combine(current_day, parsed_time)
                    if start_time is None or full_datetime < start_time:
                        start_time = full_datetime
                    end_time = full_datetime
                except ValueError:
                    pass
            combined_lines = line
            if i + 1 < len(lines):
                next_line_time_match = re.match(r'^(\d{2}:\d{2})', lines[i+1])
                if time_match and next_line_time_match and next_line_time_match.group(1) == time_match.group(1):
                    if "Content of a bag" in lines[i+1]:
                        combined_lines += "\n" + lines[i+1]
            match = loot_pattern.match(combined_lines)
            if match:
                items_str = match.group('items')
                bag_items_str = match.group('bag_items')
                for item_count, item_name_raw in re.findall(r'(\d+)?\s*([^,]+?)(?:,|$)', items_str.strip()):
                    item_name_raw = item_name_raw.strip()
                    if item_name_raw:
                        count = int(item_count) if item_count else 1
                        normalized_name = SaqueParser.get_normalized_item_name(item_name_raw, item_definitions)
                        if normalized_name:
                            loot_data[normalized_name] += count
                        else:
                            loot_data[item_name_raw.lower()] += count
                if bag_items_str:
                    for item_count, item_name_raw in re.findall(r'(\d+)?\s*([^,]+?)(?:,|$)', bag_items_str.strip()):
                        item_name_raw = item_name_raw.strip()
                        if item_name_raw:
                            count = int(item_count) if item_count else 1
                            normalized_name = SaqueParser.get_normalized_item_name(item_name_raw, item_definitions)
                            if normalized_name:
                                loot_data[normalized_name] += count
                            else:
                                loot_data[item_name_raw.lower()] += count
        if start_time and end_time and end_time < start_time:
            end_time += timedelta(days=1)
        return loot_data, start_time, end_time

    @staticmethod
    def parse_saque(path, item_definitions, ignored_items, ignored_creatures):
        drops = {}
        monster_values = defaultdict(int)
        monster_values_market = defaultdict(int)
        current_creature = None
        kill_counts = defaultdict(int)
        file_start_dt, file_end_dt = None, None
        loot_entry_start_dt, loot_entry_end_dt = None, None
        today_date = datetime.now().date()
        last_creature_was_ignored = False
        event_times = []
        try:
            with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                for raw_line in f:
                    m_channel = re.match(r'^Channel saved at (.*)$', raw_line)
                    if m_channel:
                        try:
                            dt_str = m_channel.group(1).strip()
                            parsed_dt = datetime.strptime(dt_str, '%a %b %d %H:%M:%S %Y')
                            if file_start_dt is None: file_start_dt = parsed_dt
                            file_end_dt = parsed_dt
                            continue
                        except ValueError: pass
                    m_loot_time = re.match(r'^(\d{1,2}:\d{2})\s+', raw_line)
                    if m_loot_time:
                        time_part = datetime.strptime(m_loot_time.group(1), '%H:%M').time()
                        current_loot_dt = datetime.combine(today_date, time_part)
                        if loot_entry_start_dt is None: loot_entry_start_dt = current_loot_dt
                        if loot_entry_end_dt and current_loot_dt < loot_entry_end_dt:
                            current_loot_dt += timedelta(days=1)
                        loot_entry_end_dt = current_loot_dt
                        line_content = raw_line.split(' ', 1)[1].strip()
                    else:
                        line_content = raw_line.strip()
                    loot_of_match = re.search(r'Loot of (a dead )?(.*?):', line_content, re.IGNORECASE)
                    if loot_of_match:
                        current_creature = loot_of_match.group(2).lower().strip()
                        if current_creature in ignored_creatures:
                            last_creature_was_ignored = True
                            current_creature = None
                            continue
                        else:
                            last_creature_was_ignored = False
                            kill_counts[current_creature] += 1
                    if last_creature_was_ignored:
                        if not line_content.startswith('Content of a bag'):
                            last_creature_was_ignored = False
                        continue
                    if line_content.startswith('Loot of ') or line_content.startswith('Content of a bag'):
                        items_str = line_content.split(':', 1)[1]
                        for part in items_str.split(','):
                            item_trimmed = part.strip().rstrip('.')
                            if re.fullmatch(r'^(a|an)?\s*bag$', item_trimmed, flags=re.IGNORECASE):
                                continue
                            item_name_qty_match = re.sub(r'^(a|an)\s+', '', item_trimmed, flags=re.IGNORECASE)
                            mm = re.match(r'^(\d+)\s+(.*)$', item_name_qty_match)
                            if mm:
                                qty, nam = int(mm.group(1)), mm.group(2)
                            else:
                                qty, nam = 1, item_name_qty_match
                            key = SaqueParser.get_normalized_item_name(nam, item_definitions)
                            if key in ignored_items:
                                continue
                            drops[key] = drops.get(key, 0) + qty
                            # accumulate NPC value per creature
                            if current_creature:
                                try:
                                    price = HuntCalculator.get_npc_price_only(key, item_definitions)
                                except Exception:
                                    price = 0
                                monster_values[current_creature] += int(qty * price)
                                try:
                                    mprice = HuntCalculator.get_market_price_preferentially(key, item_definitions)
                                except Exception:
                                    mprice = 0
                                monster_values_market[current_creature] += int(qty * mprice)
        except Exception as e:
            print(f"Error parsing file: {e}")
        start_ts = file_start_dt or loot_entry_start_dt or datetime.now()
        end_ts = file_end_dt or loot_entry_end_dt or start_ts
        return {'timestamp_start': start_ts.isoformat(), 'timestamp_end': end_ts.isoformat(), 'event_times': [t.isoformat() for t in event_times], 'drops': drops, 'kill_counts': dict(kill_counts), 'monster_values': dict(monster_values), 'monster_values_market': dict(monster_values_market)}
                

class HuntCalculator:
    @staticmethod
    def get_npc_price_only(item_name, item_definitions):
        item_info = next((item for item in item_definitions if item['name'].lower() == item_name.lower()), None)
        if item_info:
            return item_info.get('npc_price', item_info.get('price', 0))
        return 0

    @staticmethod
    def get_market_price_preferentially(item_name, item_definitions):
        item_info = next((item for item in item_definitions if item['name'].lower() == item_name.lower()), None)
        if item_info:
            market_price = item_info.get('market_price', 0)
            npc_price = item_info.get('npc_price', item_info.get('price', 0))
            return market_price if market_price > 0 else npc_price
        return 0

    @staticmethod
    def compute_results(main_window, items_table, player_tabs, minutes_input,
                        results_display, distribution_table):
        current_session = getattr(main_window, 'current_session', None)
        gross_npc = 0.0
        gross_market = 0.0

        items_table.blockSignals(True)
        for r in range(items_table.rowCount()):
            try:
                item_name = items_table.item(r, 0).text()
                qty_text = items_table.item(r, 1).text()
                qty = float(qty_text) if qty_text else 0

                npc_price = HuntCalculator.get_npc_price_only(item_name, main_window.defs['items'])
                market_price = HuntCalculator.get_market_price_preferentially(item_name, main_window.defs['items'])

                total_npc = qty * npc_price
                total_market = qty * market_price

                items_table.item(r, 2).setText(str(int(npc_price)))
                if items_table.item(r, 3) is None: items_table.setItem(r, 3, QTableWidgetItem())
                items_table.item(r, 3).setText(str(int(market_price)))
                if items_table.item(r, 4) is None: items_table.setItem(r, 4, QTableWidgetItem())
                items_table.item(r, 4).setText(str(int(total_npc)))
                if items_table.item(r, 5) is None: items_table.setItem(r, 5, QTableWidgetItem())
                items_table.item(r, 5).setText(str(int(total_market)))

                gross_npc += total_npc
                gross_market += total_market

            except (ValueError, AttributeError):
                continue
        items_table.blockSignals(False)

        player_data, total_sup = [], 0.0
        num_players = player_tabs.count()
        if num_players > 0:
            for i in range(num_players):
                player_widget = player_tabs.widget(i)
                player_name = player_tabs.tabText(i)
                player_table = player_widget.findChild(QTableWidget)
                player_sup_total = 0.0
                if player_table:
                    for r in range(player_table.rowCount()):
                        try:
                           player_sup_total += float(player_table.item(r, 4).text())
                        except (ValueError, AttributeError):
                            pass
                player_data.append({'name': player_name, 'supplies': player_sup_total})
                total_sup += player_sup_total

        net_npc = gross_npc - total_sup
        net_market = gross_market - total_sup

        minutes = 0
        
        manual_minutes_str = minutes_input.text()
        if manual_minutes_str:
            try:
                minutes = float(manual_minutes_str)
            except ValueError:
                minutes = 0
        elif current_session:
            try:
                # Prefer AFK-corrected minutes if enabled and event_times exist
                use_afk = False
                try:
                    use_afk = bool(getattr(main_window.hunt_controls, 'ignore_time_checkbox', None) and main_window.hunt_controls.ignore_time_checkbox.isChecked())
                except Exception:
                    use_afk = False
                if use_afk and current_session.get('event_times'):
                    threshold = int(getattr(main_window.hunt_controls, 'ignore_gap_spin', None).value()) if getattr(main_window.hunt_controls, 'ignore_gap_spin', None) else 5
                    etimes = [datetime.fromisoformat(t) for t in current_session['event_times']]
                    etimes.sort()
                    effective_seconds = 0
                    if etimes:
                        last = etimes[0]
                        effective_seconds = 60  # count at least 1 minute for the first event
                        for t in etimes[1:]:
                            gap = (t - last).total_seconds()
                            if (gap / 60.0) > threshold:
                                effective_seconds += 60  # collapse large gaps to 1 minute
                            else:
                                effective_seconds += int(gap)
                            last = t
                    minutes = max(effective_seconds / 60.0, 1)
                else:
                    start_time = datetime.fromisoformat(current_session.get('timestamp_start'))
                    end_time_str = current_session.get('timestamp_end')
                    if end_time_str:
                        end_time = datetime.fromisoformat(end_time_str)
                    else:
                        end_time = start_time
                    if end_time < start_time:
                        end_time += timedelta(days=1)
                    delta = end_time - start_time
                    minutes = max(delta.total_seconds() / 60, 1)
            except (ValueError, TypeError):
                minutes = 1
        else:
            minutes = 1

        gph_npc = int(net_npc * 60 / minutes) if minutes > 0 else 0
        gph_market = int(net_market * 60 / minutes) if minutes > 0 else 0

        results_display.gross_value_label.setText(f"{int(gross_npc):,} Gold")
        results_display.gross_market_value_label.setText(f"{int(gross_market):,} Gold")
        results_display.sup_value_label.setText(f"{int(total_sup):,} Gold")

        results_display.net_value_label.setText(f"{int(net_npc):,} Gold")
        results_display.net_market_value_label.setText(f"{int(net_market):,} Gold")
        
        results_display.gph_value_label.setText(f"{int(gph_npc):,} Gold/h")
        results_display.gph_market_value_label.setText(f"{int(gph_market):,} Gold/h")

        for label, value in [(results_display.net_value_label, net_npc),
                             (results_display.gph_value_label, gph_npc),
                             (results_display.net_market_value_label, net_market),
                             (results_display.gph_market_value_label, gph_market)]:
            css_class = "positive" if value > 0 else "negative" if value < 0 else ""
            label.setProperty("class", css_class)
            label.style().polish(label)
            
        # --- INÍCIO DA ALTERAÇÃO (LÓGICA DE DISTRIBUIÇÃO) ---
        net_profit_share_npc = net_npc / num_players if num_players > 0 else 0
        net_profit_share_market = net_market / num_players if num_players > 0 else 0
        
        distribution_table.setRowCount(num_players)
        if num_players > 0:
            for i, p_data in enumerate(player_data):
                player_supply_cost = p_data['supplies']
                
                # O valor que o jogador recebe é o custo que ele teve (reembolso) + sua parte no lucro
                receives_npc = net_profit_share_npc + player_supply_cost
                receives_market = net_profit_share_market + player_supply_cost

                # Coluna 0: Nome do Jogador
                distribution_table.setItem(i, 0, QTableWidgetItem(p_data['name']))
                
                # Coluna 1: Custo Suprimentos
                supplies_item = QTableWidgetItem(f"{int(player_supply_cost):,}")
                supplies_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                distribution_table.setItem(i, 1, supplies_item)
                
                # Coluna 2: Parte no Lucro (NPC)
                share_item = QTableWidgetItem(f"{int(net_profit_share_npc):,}")
                share_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                distribution_table.setItem(i, 2, share_item)
                
                # Coluna 3: Deve Receber (NPC)
                receive_item_npc = QTableWidgetItem(f"{int(receives_npc):,}")
                receive_item_npc.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                distribution_table.setItem(i, 3, receive_item_npc)

                # Coluna 4: Deve Receber (Market)
                receive_item_market = QTableWidgetItem(f"{int(receives_market):,}")
                receive_item_market.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                distribution_table.setItem(i, 4, receive_item_market)
        # --- FIM DA ALTERAÇÃO ---

from datetime import datetime

def compute_active_minutes(timestamps, ignore_mins=5):
    if not timestamps:
        return 0
    active = 1
    for prev, cur in zip(timestamps, timestamps[1:]):
        gap = max(1, int((cur - prev).total_seconds() // 60))
        active += 1 if gap <= ignore_mins else gap
    return active
