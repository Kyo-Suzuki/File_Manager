import sys
import os
import json
import shutil
import re
from datetime import datetime
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QFileDialog, QTextEdit, QPlainTextEdit,
                             QGroupBox, QListWidget, QListWidgetItem,
                             QListView, QTreeView, QAbstractItemView)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont
from custom_dialog import QMessageBox

def app_path(relative_path):
    """実行ファイル（.exe）と同じ階層の外部ファイルからパスを取得します。"""
    if getattr(sys, 'frozen', False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class TripleStagePatchManager(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # バージョン情報の読み込み
        self.VERSION = ""
        try:
            with open(app_path("version.json"), "r", encoding="utf-8") as f:
                data = json.load(f)
                self.VERSION = data.get("version", "")
        except Exception:
            pass

        title = "ファイルマネージャー"
        if self.VERSION:
            title += f" v{self.VERSION}"
        self.setWindowTitle(title)
        self.resize(1400, 900)
        
        # 設定ファイルのパス (実行ファイルと同じフォルダ)
        self.SETTINGS_FILE = app_path("settings.json")
        
        self.apply_styles()
        self.init_ui()
        self.load_settings()

    @property
    def master_meta_file(self):
        """レシピフォルダ内のメタデータ一括管理ファイルのパス"""
        recipe_dir = self.txt_recipe_dir.text()
        return os.path.join(recipe_dir, "patch_history.json") if recipe_dir else ""

    def apply_styles(self):
        
        # 初期状態でレシピフォルダが未設定かつ、デフォルトのRecipeフォルダが存在する場合
        if not self.txt_recipe_dir.text() and os.path.exists(app_path("Recipe")):
            self.txt_recipe_dir.setText(app_path("Recipe"))
            self.reload_recipes_list()

        self.log("システムが起動しました。")

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #f8f9fa; }
            QWidget { color: #212529; font-family: 'Meiryo', 'Segoe UI', sans-serif; font-size: 14px; }
            QGroupBox { border: 1px solid #dee2e6; border-radius: 12px; margin-top: 20px; font-weight: bold; background-color: #ffffff; }
            QGroupBox::title { subcontrol-origin: margin; left: 15px; padding: 0 10px; color: #007bff; }
            QLineEdit { background-color: #ffffff; border: 1px solid #ced4da; border-radius: 6px; padding: 10px; color: #212529; }
            QLineEdit:focus { border: 2px solid #007bff; background-color: #f0f7ff; }
            QPushButton { background-color: #e9ecef; border: 1px solid #dee2e6; border-radius: 6px; padding: 10px 20px; font-weight: bold; color: #495057; }
            QPushButton:hover { background-color: #dee2e6; }
            QPushButton#btn_run { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0062ff, stop:1 #00a2ff); color: white; border: none; }
            QPushButton#btn_run:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0052ee, stop:1 #0092ee); }
            QPushButton#btn_rollback { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff4b2b, stop:1 #ff416c); color: white; border: none; }
            QPushButton#btn_rollback:hover { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ee3b1b, stop:1 #ee315c); }
            QListWidget { background-color: #ffffff; border: 1px solid #dee2e6; border-radius: 8px; padding: 5px; outline: none; }
            QListWidget::item { padding: 12px; border-bottom: 1px solid #f1f3f5; border-radius: 4px; margin: 2px; }
            QListWidget::item:selected { background-color: #e7f1ff; color: #0056b3; font-weight: bold; border-left: 4px solid #007bff; }
            QListWidget::item:hover { background-color: #f8f9fa; }
            QPlainTextEdit { background-color: #ffffff; border: 1px solid #dee2e6; border-radius: 8px; color: #495057; font-family: 'Consolas', 'Meiryo', monospace; font-size: 12px; }
        """)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        left_column = QVBoxLayout()
        recipe_nav_group = QGroupBox("レシピ・適用履歴")
        recipe_nav_layout = QVBoxLayout(recipe_nav_group)

        recipe_dir_label = QLabel("レシピの保存先フォルダ:")
        recipe_dir_label.setStyleSheet("color: #6c757d; font-size: 12px;")
        recipe_nav_layout.addWidget(recipe_dir_label)
        
        recipe_dir_picker = QHBoxLayout()
        self.txt_recipe_dir = QLineEdit()
        self.txt_recipe_dir.setPlaceholderText("*.json が格納されているフォルダを選択...")
        btn_recipe_dir = QPushButton("開く")
        btn_recipe_dir.setFixedWidth(80)
        btn_recipe_dir.clicked.connect(self.browse_recipe_dir)
        recipe_dir_picker.addWidget(self.txt_recipe_dir)
        recipe_dir_picker.addWidget(btn_recipe_dir)
        recipe_nav_layout.addLayout(recipe_dir_picker)

        lists_layout = QHBoxLayout()
        recipe_vbox = QVBoxLayout()
        recipe_vbox.addWidget(QLabel("レシピ一覧:"))
        self.lst_recipes = QListWidget()
        self.lst_recipes.itemSelectionChanged.connect(self.on_recipe_selected)
        recipe_vbox.addWidget(self.lst_recipes)
        lists_layout.addLayout(recipe_vbox, 1)

        history_vbox = QVBoxLayout()
        history_vbox.addWidget(QLabel("このレシピの適用履歴:"))
        self.lst_history = QListWidget()
        self.lst_history.setStyleSheet("""
            QListWidget { background-color: #eef2f7; border: 1px solid #cbd5e1; border-radius: 6px; padding: 4px; }
            QListWidget::item { background: transparent; border: none; padding: 0px; margin: 0px; }
            QListWidget::item:selected { background-color: #e7f1ff; border-radius: 6px; border-left: 4px solid #007bff; }
            QListWidget::item:hover { background-color: #e2e8f0; border-radius: 6px; }
        """)
        self.lst_history.setSpacing(4)
        self.lst_history.itemClicked.connect(self.on_history_selected)
        history_vbox.addWidget(self.lst_history)
        lists_layout.addLayout(history_vbox, 2)
        recipe_nav_layout.addLayout(lists_layout)
        left_column.addWidget(recipe_nav_group, 1)
        
        self.desc_container = QWidget()
        desc_container_layout = QVBoxLayout(self.desc_container)
        desc_container_layout.setContentsMargins(0, 5, 0, 0)
        self.btn_toggle_desc = QPushButton("▶ レシピ説明を表示")
        self.btn_toggle_desc.setFixedHeight(32)
        self.btn_toggle_desc.setStyleSheet("QPushButton { background-color: #e7f1ff; border: 1px solid #ced4da; border-radius: 6px; text-align: left; padding: 0 12px; font-weight: bold; color: #0056b3; }")
        self.btn_toggle_desc.clicked.connect(self.toggle_description)
        self.txt_desc = QTextEdit()
        self.txt_desc.setReadOnly(True)
        self.txt_desc.setFixedHeight(180)
        self.txt_desc.setVisible(False)
        desc_container_layout.addWidget(self.btn_toggle_desc)
        desc_container_layout.addWidget(self.txt_desc)
        left_column.addWidget(self.desc_container, 0)
        main_layout.addLayout(left_column, 4)

        right_column = QVBoxLayout()
        arg_group = QGroupBox("パッチ構成（引数）")
        arg_layout = QVBoxLayout(arg_group)
        arg_style = "QLineEdit { font-size: 15px; font-weight: bold; color: #007bff; background-color: #ffffff; border: 1px solid #dee2e6; border-radius: 4px; padding: 6px; } QLineEdit:disabled { background-color: #e9ecef; color: #6c757d; }"
        btn_file_style = "QPushButton { background-color: #f8f9fa; border: 1px solid #ced4da; border-radius: 4px; color: #495057; font-weight: bold; font-size: 12px; } QPushButton:hover { background-color: #e2e6ea; } QPushButton:disabled { background-color: #e9ecef; color: #adb5bd; }"

        for i in range(1, 4):
            lbl = QLabel(["メイン引数 {M} (カンマ区切りで複数指定可)", "サブ引数1 {S1} (個別指定のみ)", "サブ引数2 {S2} (個別指定のみ)"][i-1])
            lbl.setStyleSheet("color: #495057; font-size: 12px; font-weight: bold;")
            row = QHBoxLayout()
            txt = QLineEdit()
            txt.setPlaceholderText("レシピを選択してください")
            txt.setEnabled(False)
            txt.setFixedHeight(38)
            txt.setStyleSheet(arg_style)
            txt.textChanged.connect(self.resolve_target_path)
            btn = QPushButton("参照...")
            btn.setFixedWidth(75)
            btn.setFixedHeight(38)
            btn.setEnabled(False)
            btn.setStyleSheet(btn_file_style)
            setattr(self, f"txt_arg{i}", txt)
            setattr(self, f"btn_file{i}", btn)
            row.addWidget(txt)
            row.addWidget(btn)
            arg_layout.addWidget(lbl)
            arg_layout.addLayout(row)
        
        self.btn_file1.clicked.connect(self.browse_arg1_files)
        self.btn_file2.clicked.connect(self.browse_arg2_file)
        self.btn_file3.clicked.connect(self.browse_arg3_file)
        right_column.addWidget(arg_group)

        self.txt_target = QLineEdit()
        self.txt_target.setVisible(False)

        action_layout = QVBoxLayout()
        self.btn_run = QPushButton("パッチを適用（イニシャライズ）")
        self.btn_run.setObjectName("btn_run")
        self.btn_run.setFixedHeight(50)
        self.btn_run.clicked.connect(self.run_patch)
        btn_row = QHBoxLayout()
        self.btn_undo = QPushButton("選択した履歴を戻す（部分復元）")
        self.btn_undo.setFixedHeight(40)
        self.btn_undo.clicked.connect(self.run_undo_selected)
        self.btn_rollback = QPushButton("全変更を破棄（初期化）")
        self.btn_rollback.setObjectName("btn_rollback")
        self.btn_rollback.setFixedHeight(40)
        self.btn_rollback.clicked.connect(self.run_rollback)
        action_layout.addWidget(self.btn_run)
        btn_row.addWidget(self.btn_undo)
        btn_row.addWidget(self.btn_rollback)
        action_layout.addLayout(btn_row)
        right_column.addLayout(action_layout)

        log_group = QGroupBox("実行ログ / 進捗履歴")
        log_layout = QVBoxLayout(log_group)
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setStyleSheet("QPlainTextEdit { border: none; background-color: #ffffff; }")
        log_layout.addWidget(self.txt_log)
        right_column.addWidget(log_group)
        main_layout.addLayout(right_column, 3)

    def load_settings(self):
        if os.path.exists(self.SETTINGS_FILE):
            try:
                with open(self.SETTINGS_FILE, "r", encoding="utf-8") as f:
                    settings = json.load(f)
                recipe_dir = settings.get("recipe_dir", "")
                if recipe_dir and os.path.exists(recipe_dir):
                    self.txt_recipe_dir.setText(recipe_dir)
                    self.reload_recipes_list()
            except Exception: pass

    def save_settings(self):
        try:
            settings = {"recipe_dir": self.txt_recipe_dir.text()}
            with open(self.SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
        except Exception: pass

    def get_desktop_path(self):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.exists(desktop): desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
        return os.path.normpath(desktop if os.path.exists(desktop) else os.path.expanduser("~"))

    def get_resolve_start_dir(self, target_arg_index):
        fallback = self.get_desktop_path()
        selected = self.lst_recipes.selectedItems()
        if not selected: return fallback
        try:
            with open(selected[0].data(Qt.UserRole), "r", encoding="utf-8") as f:
                template = json.load(f).get("target_root", "")
            if not template: return fallback
            args = [self.txt_arg1.text().split(",")[0].strip() if target_arg_index != 1 else "", self.txt_arg2.text().strip() if target_arg_index != 2 else "", self.txt_arg3.text().strip() if target_arg_index != 3 else ""]
            resolved = os.path.normpath(self.replace_placeholders(template, args))
            if any(p in resolved for p in ["{M}", "{S1}", "{S2}", "None", "."]): return fallback
            while resolved and not os.path.exists(resolved): resolved = os.path.dirname(resolved)
            return resolved if resolved and os.path.isdir(resolved) else fallback
        except Exception: return fallback

    def browse_recipe_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "レシピ保存先フォルダ選択")
        if dir_path:
            self.txt_recipe_dir.setText(os.path.normpath(dir_path))
            self.save_settings()
            self.reload_recipes_list()

    def browse_arg1_files(self):
        from custom_dialog import FileOrFolderDialog
        choice = QMessageBox.file_or_folder(self, "対象選択", "選択する対象の種類を選んでください。")
        if choice == -1: return
        start_dir = self.get_resolve_start_dir(1)
        if choice == FileOrFolderDialog.FILE:
            files, _ = QFileDialog.getOpenFileNames(self, "ファイル選択", start_dir)
            if files: self.txt_arg1.setText(",".join([os.path.normpath(p) for p in files]))
        elif choice == FileOrFolderDialog.FOLDER:
            dir_path = QFileDialog.getExistingDirectory(self, "フォルダ選択", start_dir)
            if dir_path:
                normalized = os.path.normpath(dir_path)
                current = self.txt_arg1.text().strip()
                self.txt_arg1.setText(f"{current},{normalized}" if current else normalized)

    def browse_arg2_file(self):
        from custom_dialog import FileOrFolderDialog
        choice = QMessageBox.file_or_folder(self, "対象選択", "選択する対象の種類を選んでください。")
        if choice == -1: return
        start_dir = self.get_resolve_start_dir(2)
        if choice == FileOrFolderDialog.FILE:
            f, _ = QFileDialog.getOpenFileName(self, "ファイル選択", start_dir)
            if f: self.txt_arg2.setText(os.path.normpath(f))
        elif choice == FileOrFolderDialog.FOLDER:
            d = QFileDialog.getExistingDirectory(self, "フォルダ選択", start_dir)
            if d: self.txt_arg2.setText(os.path.normpath(d))

    def browse_arg3_file(self):
        from custom_dialog import FileOrFolderDialog
        choice = QMessageBox.file_or_folder(self, "対象選択", "選択する対象の種類を選んでください。")
        if choice == -1: return
        start_dir = self.get_resolve_start_dir(3)
        if choice == FileOrFolderDialog.FILE:
            f, _ = QFileDialog.getOpenFileName(self, "ファイル選択", start_dir)
            if f: self.txt_arg3.setText(os.path.normpath(f))
        elif choice == FileOrFolderDialog.FOLDER:
            d = QFileDialog.getExistingDirectory(self, "フォルダ選択", start_dir)
            if d: self.txt_arg3.setText(os.path.normpath(d))

    def reload_recipes_list(self):
        self.lst_recipes.clear()
        self.lst_history.clear()
        self.txt_target.clear()
        recipe_dir = self.txt_recipe_dir.text()
        if not os.path.exists(recipe_dir): return
        for file in os.listdir(recipe_dir):
            if file.endswith(".json"):
                full_path = os.path.join(recipe_dir, file)
                display_name = os.path.splitext(file)[0]
                try:
                    with open(full_path, "r", encoding="utf-8") as f:
                        display_name = json.load(f).get("recipe_name", display_name)
                except Exception: pass
                item = QListWidgetItem(display_name)
                item.setData(Qt.UserRole, full_path)
                self.lst_recipes.addItem(item)

    def on_recipe_selected(self):
        selected = self.lst_recipes.selectedItems()
        if selected:
            path = selected[0].data(Qt.UserRole)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.print_recipe_summary(data)
            except Exception: pass
            self.resolve_target_path()

    def resolve_target_path(self):
        selected = self.lst_recipes.selectedItems()
        if not selected:
            self.txt_target.clear()
            self.txt_desc.clear()
            for i in range(1, 4):
                getattr(self, f"txt_arg{i}").clear()
                getattr(self, f"txt_arg{i}").setEnabled(False)
                getattr(self, f"btn_file{i}").setEnabled(False)
            return
        try:
            with open(selected[0].data(Qt.UserRole), "r", encoding="utf-8") as f:
                raw = f.read()
            for i, tag in enumerate(["{M}", "{S1}", "{S2}"], 1):
                has = tag in raw
                getattr(self, f"txt_arg{i}").setEnabled(has)
                getattr(self, f"btn_file{i}").setEnabled(has)
                getattr(self, f"txt_arg{i}").setPlaceholderText("入力が必要" if has else "不要")
            data = json.loads(raw)
            args = [self.txt_arg1.text().split(",")[0].strip(), self.txt_arg2.text().strip(), self.txt_arg3.text().strip()]
            resolved = self.replace_placeholders(data.get("target_root", ""), args)
            self.txt_target.setText(os.path.normpath(resolved) if resolved else "")
            self.reload_history_list()
        except Exception: pass

    def print_recipe_summary(self, recipe_data):
        def hl(t): return t.replace("{M}", "<b>{M}</b>").replace("{S1}", "<b>{S1}</b>").replace("{S2}", "<b>{S2}</b>")
        lines = []
        if recipe_data.get("description"): lines.extend(["<b>【レシピ概要】</b>", recipe_data["description"], ""])
        if recipe_data.get("target_root"): lines.extend(["<b>【適用先】</b>", hl(recipe_data["target_root"]), ""])
        lines.append("<b>【手順】</b>")
        for i, step in enumerate(recipe_data.get("steps", []), 1):
            act = step.get("action")
            lines.append(f" {i}. <b>[{act}]</b> {hl(str(step.get('destination_relative') or step.get('target_relative') or step.get('target_file') or ''))}")
        self.txt_desc.setHtml("<br>".join(lines))

    def toggle_description(self):
        vis = not self.txt_desc.isVisible()
        self.txt_desc.setVisible(vis)
        self.btn_toggle_desc.setText("▼ 折りたたむ" if vis else "▶ レシピ説明を表示")

    def on_history_selected(self, item):
        """履歴アイテムがクリックされた際、その時の引数セットを入力欄に復元する"""
        history_id = item.data(Qt.UserRole)
        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes or not os.path.exists(self.master_meta_file):
            return
            
        try:
            with open(selected_recipes[0].data(Qt.UserRole), "r", encoding="utf-8") as f:
                name = json.load(f).get("recipe_name")
            with open(self.master_meta_file, "r", encoding="utf-8") as f:
                history = json.load(f).get("recipes", {}).get(name, {}).get("history", {})
                entry = history.get(history_id)
            
            if entry and "args_list" in entry:
                args = entry["args_list"]
                if len(args) >= 1: self.txt_arg1.setText(args[0])
                if len(args) >= 2: self.txt_arg2.setText(args[1])
                if len(args) >= 3: self.txt_arg3.setText(args[2])
                self.log(f"履歴 {history_id} から引数を復元しました。")
        except Exception: pass

    def reload_history_list(self):
        self.lst_history.clear()
        selected = self.lst_recipes.selectedItems()
        if not selected or not os.path.exists(self.master_meta_file): return
        try:
            with open(selected[0].data(Qt.UserRole), "r", encoding="utf-8") as f:
                name = json.load(f).get("recipe_name")
            with open(self.master_meta_file, "r", encoding="utf-8") as f:
                history = json.load(f).get("recipes", {}).get(name, {}).get("history", {})
            for h_id, entry in sorted(history.items(), reverse=True):
                widget = QWidget()
                widget.setFixedHeight(65)
                layout = QVBoxLayout(widget)
                layout.setContentsMargins(10, 5, 10, 5)
                lbl_arg = QLabel(f"{entry.get('argument')}")
                lbl_arg.setStyleSheet("font-weight: bold;")
                lbl_target = QLabel(f"場所: {entry.get('target_root')}")
                lbl_target.setStyleSheet("font-size: 10px; color: #007bff;")
                lbl_id = QLabel(h_id)
                lbl_id.setStyleSheet("font-size: 9px; color: #888;")
                layout.addWidget(lbl_arg); layout.addWidget(lbl_target); layout.addWidget(lbl_id)
                item = QListWidgetItem()
                item.setData(Qt.UserRole, h_id)
                item.setSizeHint(QSize(200, 65))
                self.lst_history.addItem(item)
                self.lst_history.setItemWidget(item, widget)
        except Exception: pass

    def log(self, text):
        self.txt_log.appendPlainText(f"[{datetime.now().strftime('%H:%M:%S')}] {text}")

    def replace_placeholders(self, t, args):
        padded = list(args) + [""] * (3 - len(args))
        return t.replace("{M}", padded[0]).replace("{S1}", padded[1]).replace("{S2}", padded[2])

    def run_patch(self):
        selected = self.lst_recipes.selectedItems()
        if not selected: return
        recipe_path = selected[0].data(Qt.UserRole)
        try:
            with open(recipe_path, "r", encoding="utf-8") as f: raw = f.read()
            data = json.loads(raw)
            name = data.get("recipe_name")
            val1_list = [v.strip() for v in self.txt_arg1.text().split(",") if v.strip()] or [""]
            
            if os.path.exists(self.master_meta_file):
                with open(self.master_meta_file, "r", encoding="utf-8") as f: master = json.load(f)
            else: master = {"recipes": {}}
            
            recipe_entry = master["recipes"].setdefault(name, {"history": {}, "initial_backups": {}})
            
            for v1 in val1_list:
                args = [v1, self.txt_arg2.text().strip(), self.txt_arg3.text().strip()]
                target = os.path.normpath(self.replace_placeholders(data.get("target_root", ""), args))
                if not target or target == ".": continue
                
                recipe = json.loads(self.replace_placeholders(raw, [json.dumps(a, ensure_ascii=False)[1:-1] for a in args]))
                h_id = f"PATCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(recipe_entry['history']):02d}"
                affected = []
                
                for step in recipe.get("steps", []):
                    act = step.get("action")
                    rel_paths = [step.get(k) for k in ["destination_relative", "target_relative", "source_relative", "target_file"] if step.get(k)]
                    for rel in rel_paths:
                        full = os.path.join(target, rel)
                        if os.path.exists(full):
                            bak_map = recipe_entry["initial_backups"].setdefault(target, {})
                            if rel not in bak_map:
                                bak = full + (".orig_dir" if os.path.isdir(full) else ".orig")
                                if not os.path.exists(bak):
                                    if os.path.isdir(full): shutil.copytree(full, bak)
                                    else: shutil.copy2(full, bak)
                                bak_map[rel] = bak
                    
                    # 実際の操作
                    dest = os.path.join(target, step.get("destination_relative", ""))
                    if act == "copy_directory":
                        if os.path.exists(dest): shutil.rmtree(dest)
                        shutil.copytree(step.get("source"), dest)
                        affected.append(step.get("destination_relative"))
                    elif act == "copy_file":
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        shutil.copy2(step.get("source"), dest)
                        affected.append(step.get("destination_relative"))
                    elif act == "delete":
                        t_path = os.path.join(target, step.get("target_relative"))
                        if os.path.exists(t_path):
                            if os.path.isdir(t_path): shutil.rmtree(t_path)
                            else: os.remove(t_path)
                            affected.append(step.get("target_relative"))
                    elif act in ["rename", "move"]:
                        s_path = os.path.join(target, step.get("source_relative"))
                        d_path = os.path.join(target, step.get("destination_relative"))
                        os.makedirs(os.path.dirname(d_path), exist_ok=True)
                        if os.path.exists(d_path):
                            if os.path.isdir(d_path): shutil.rmtree(d_path)
                            else: os.remove(d_path)
                        if act == "rename": os.rename(s_path, d_path)
                        else: shutil.move(s_path, d_path)
                        affected.extend([step.get("source_relative"), step.get("destination_relative")])
                    elif act == "text_replace":
                        t_path = os.path.join(target, step.get("target_file"))
                        with open(t_path, "r", encoding=recipe.get("encoding", "shift_jis"), errors="ignore") as f: content = f.read()
                        for f_s, r_s in step.get("replacements", []):
                            content = re.sub(f_s, r_s, content) if step.get("regex") else content.replace(f_s, r_s)
                        with open(t_path, "w", encoding=recipe.get("encoding", "shift_jis"), newline="") as f: f.write(content)
                        affected.append(step.get("target_file"))
                    elif act == "text_append":
                        t_path = os.path.join(target, step.get("target_file"))
                        with open(t_path, "a", encoding=recipe.get("encoding", "shift_jis")) as f: f.write("\n" + step.get("text", ""))
                        affected.append(step.get("target_file"))

                recipe_entry["history"][h_id] = {
                    "timestamp": datetime.now().isoformat(),
                    "argument": ", ".join(filter(None, args)),
                    "args_list": args,
                    "target_root": target,
                    "affected_files": list(set(affected))
                }
            
            with open(self.master_meta_file, "w", encoding="utf-8") as f: json.dump(master, f, ensure_ascii=False, indent=2)
            
            # 完了後に入力欄をクリア
            self.txt_arg1.clear()
            self.txt_arg2.clear()
            self.txt_arg3.clear()
            
            self.reload_history_list()
            QMessageBox.information(self, "完了", "パッチ適用が完了しました。")
        except Exception as e: QMessageBox.critical(self, "エラー", str(e))

    def run_undo_selected(self):
        sel = self.lst_history.selectedItems()
        if not sel: return
        h_id = sel[0].data(Qt.UserRole)
        with open(self.lst_recipes.selectedItems()[0].data(Qt.UserRole), "r", encoding="utf-8") as f: name = json.load(f).get("recipe_name")
        try:
            with open(self.master_meta_file, "r", encoding="utf-8") as f: master = json.load(f)
            entry = master["recipes"][name]["history"].get(h_id)
            if not entry: return
            target = entry["target_root"]
            for rel in entry.get("affected_files", []):
                full = os.path.join(target, rel)
                bak_f, bak_d = full + ".orig", full + ".orig_dir"
                if os.path.exists(bak_d):
                    if os.path.exists(full): shutil.rmtree(full)
                    shutil.copytree(bak_d, full)
                elif os.path.exists(bak_f):
                    if os.path.exists(full): os.remove(full)
                    shutil.copy2(bak_f, full)
            del master["recipes"][name]["history"][h_id]
            with open(self.master_meta_file, "w", encoding="utf-8") as f: json.dump(master, f, ensure_ascii=False, indent=2)
            self.reload_history_list()
            QMessageBox.information(self, "完了", "パッチを取り消しました。")
        except Exception as e: QMessageBox.critical(self, "エラー", str(e))

    def run_rollback(self):
        target = self.txt_target.text()
        if not target or not os.path.exists(self.master_meta_file): return
        with open(self.lst_recipes.selectedItems()[0].data(Qt.UserRole), "r", encoding="utf-8") as f: name = json.load(f).get("recipe_name")
        if QMessageBox.question(self, "確認", f"{target} の全変更を破棄しますか？") != QMessageBox.Yes: return
        try:
            with open(self.master_meta_file, "r", encoding="utf-8") as f: master = json.load(f)
            entry = master["recipes"].get(name, {})
            baks = entry.get("initial_backups", {}).get(target, {})
            for rel, bak in baks.items():
                full = os.path.join(target, rel)
                if os.path.exists(bak):
                    if os.path.exists(full):
                        if os.path.isdir(full): shutil.rmtree(full)
                        else: os.remove(full)
                    if os.path.isdir(bak): shutil.copytree(bak, full)
                    else: shutil.copy2(bak, full)
            if target in entry.get("initial_backups", {}): del entry["initial_backups"][target]
            hist = entry.get("history", {})
            for hid in [k for k, v in hist.items() if v.get("target_root") == target]: del hist[hid]
            with open(self.master_meta_file, "w", encoding="utf-8") as f: json.dump(master, f, ensure_ascii=False, indent=2)
            self.reload_history_list()
            QMessageBox.information(self, "完了", "初期状態に復元しました。")
        except Exception as e: QMessageBox.critical(self, "エラー", str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TripleStagePatchManager()
    window.show()
    sys.exit(app.exec())
