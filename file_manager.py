import sys
import os

# 共通ライブラリ(カスタムダイアログ)のパスを追加
common_lib_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Custom_dialog")
if common_lib_path not in sys.path:
    sys.path.append(common_lib_path)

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
from PySide6.QtGui import QFont, QIcon
from custom_dialog import QMessageBox

def resource_path(relative_path):
    """ビルド時に内部に同梱されたリソースのパスを返します。"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def app_path(relative_path):
    """実行ファイル（.exe）と同じ階層の外部ファイルのパスを返します。"""
    if getattr(sys, 'frozen', False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class TripleStagePatchManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.TARGET_SELECT_CANCEL = 0
        self.TARGET_SELECT_FILE = 10
        self.TARGET_SELECT_FOLDER = 20
        
        # アイコンの設定
        icon_path = resource_path("icon/app_icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # バージョン情報の読み込み
        self.VERSION = ""
        try:
            with open(resource_path("version.json"), "r", encoding="utf-8-sig") as f:
                data = json.load(f)
                self.VERSION = data.get("version", "")
        except Exception:
            pass

        title = "ファイルマネージャー"
        if self.VERSION:
            title += f" v{self.VERSION}"
        self.setWindowTitle(title)
        self.resize(1600, 900)
        
        # 設定ファイルのパス (実行ファイルと同じフォルダ)
        self.SETTINGS_FILE = app_path("settings.json")
        
        self.apply_styles()
        self.init_ui()
        self.load_settings()

        if not self.txt_recipe_dir.text() and os.path.exists(app_path("Recipe")):
            self.txt_recipe_dir.setText(app_path("Recipe"))
            self.reload_recipes_list()

        self.log("システムが起動しました。")

    @property
    def master_meta_file(self):
        """レシピフォルダ内のメタデータ一括管理ファイルのパス"""
        recipe_dir = self.txt_recipe_dir.text()
        return os.path.join(recipe_dir, "_patch_history.json") if recipe_dir else ""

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
        btn_reload_recipes = QPushButton("更新")
        btn_reload_recipes.setFixedWidth(80)
        btn_reload_recipes.clicked.connect(self.reload_recipes_list)
        recipe_dir_picker.addWidget(self.txt_recipe_dir)
        recipe_dir_picker.addWidget(btn_recipe_dir)
        recipe_dir_picker.addWidget(btn_reload_recipes)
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
            QListWidget { 
                background-color: #f1f5f9; 
                border: 1px solid #cbd5e1; 
                border-radius: 8px; 
                padding: 6px; 
                outline: none; 
            }
            QListWidget::item { 
                background-color: #ffffff; 
                border: 1px solid #e2e8f0; 
                border-left: 4px solid #cbd5e1; 
                border-radius: 6px; 
                margin-bottom: 6px; 
                padding: 0px;
            }
            QListWidget::item:hover { 
                background-color: #f8fafc; 
                border-left: 4px solid #94a3b8; 
            }
            QListWidget::item:selected { 
                background-color: #eff6ff; 
                border: 1px solid #3b82f6; 
                border-left: 4px solid #3b82f6; 
            }
            QListWidget::item:selected:hover {
                background-color: #dbeafe;
                border-left: 4px solid #2563eb;
            }
        """)
        self.lst_history.setSpacing(0)
        self.lst_history.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.lst_history.itemSelectionChanged.connect(self.on_history_selected)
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
            lbl = QLabel(["メイン引数 {M} (重複不可・カンマ区切りで複数指定可)", "サブ引数1 {S1} (個別指定のみ)", "サブ引数2 {S2} (個別指定のみ)"][i-1])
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

        # タブ移動順序の設定
        self.setTabOrder(self.txt_arg1, self.txt_arg2)
        self.setTabOrder(self.txt_arg2, self.txt_arg3)
        self.setTabOrder(self.txt_arg3, self.btn_file1)
        self.setTabOrder(self.btn_file1, self.btn_file2)
        self.setTabOrder(self.btn_file2, self.btn_file3)

        right_column.addWidget(arg_group)

        self.txt_target = QLineEdit()
        self.txt_target.setVisible(False)

        action_layout = QVBoxLayout()
        self.btn_run = QPushButton("パッチを適用")
        self.btn_run.setObjectName("btn_run")
        self.btn_run.setFixedHeight(50)
        self.btn_run.clicked.connect(self.run_patch)
        btn_row = QHBoxLayout()
        self.btn_undo = QPushButton("選択した履歴を削除・復元")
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
                with open(self.SETTINGS_FILE, "r", encoding="utf-8-sig") as f:
                    settings = json.load(f)
                recipe_dir = settings.get("recipe_dir", "")
                if recipe_dir and os.path.exists(recipe_dir):
                    self.txt_recipe_dir.setText(recipe_dir)
                    self.reload_recipes_list()
                    self.log(f"前回のレシピフォルダを復元: {recipe_dir}")
            except Exception as e:
                self.log(f"設定読み込みエラー: {str(e)}")

    def save_settings(self):
        try:
            settings = {"recipe_dir": self.txt_recipe_dir.text()}
            with open(self.SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log(f"設定保存エラー: {str(e)}")

    def get_desktop_path(self):
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.exists(desktop): desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
        return os.path.normpath(desktop if os.path.exists(desktop) else os.path.expanduser("~"))

    def get_recipe_fallback_dir(self):
        recipe_dir = self.txt_recipe_dir.text().strip()
        if recipe_dir and os.path.isdir(recipe_dir):
            return os.path.normpath(recipe_dir)
        return self.get_desktop_path()

    def get_resolve_start_dir(self, target_arg_index):
        fallback = self.get_recipe_fallback_dir()
        selected = self.lst_recipes.selectedItems()
        if not selected: return fallback
        try:
            with open(selected[0].data(Qt.UserRole), "r", encoding="utf-8-sig") as f:
                template = json.load(f).get("target_root", "")
            if not template: return fallback
            args = [self.txt_arg1.text().split(",")[0].strip() if target_arg_index != 1 else "", self.txt_arg2.text().strip() if target_arg_index != 2 else "", self.txt_arg3.text().strip() if target_arg_index != 3 else ""]
            resolved = os.path.normpath(self.replace_placeholders(template, args))
            if resolved in ["", ".", "None"] or any(p in resolved for p in ["{M}", "{S1}", "{S2}"]): return fallback
            while resolved and not os.path.exists(resolved): resolved = os.path.dirname(resolved)
            return resolved if resolved and os.path.isdir(resolved) else fallback
        except Exception: return fallback

    def browse_recipe_dir(self):
        current_dir = self.txt_recipe_dir.text().strip()
        if not current_dir or not os.path.isdir(current_dir):
            current_dir = app_path("Recipe")
        dir_path = QFileDialog.getExistingDirectory(self, "レシピ保存先フォルダ選択", current_dir)
        if dir_path:
            self.txt_recipe_dir.setText(os.path.normpath(dir_path))
            self.save_settings()
            self.reload_recipes_list()

    def select_target_type(self):
        return QMessageBox.select(
            self,
            "対象選択",
            "選択する対象の種類を選んでください。",
            buttons=[
                (self.TARGET_SELECT_FILE, "ファイルを選ぶ"),
                (self.TARGET_SELECT_FOLDER, "フォルダを選ぶ"),
            ],
            cancel_button=(self.TARGET_SELECT_CANCEL, "キャンセル"),
        )

    def browse_arg1_files(self):
        choice = self.select_target_type()
        if choice == self.TARGET_SELECT_CANCEL:
            return

        start_dir = self.get_resolve_start_dir(1)
        if choice == self.TARGET_SELECT_FILE:
            files, _ = QFileDialog.getOpenFileNames(self, "ファイル選択", start_dir)
            if files:
                new_paths = ",".join([os.path.normpath(p) for p in files])
                current = self.txt_arg1.text().strip()
                self.txt_arg1.setText(f"{current},{new_paths}" if current else new_paths)
        elif choice == self.TARGET_SELECT_FOLDER:
            dir_path = QFileDialog.getExistingDirectory(self, "フォルダ選択", start_dir)
            if dir_path:
                normalized = os.path.normpath(dir_path)
                current = self.txt_arg1.text().strip()
                self.txt_arg1.setText(f"{current},{normalized}" if current else normalized)

    def browse_arg2_file(self):
        choice = self.select_target_type()
        if choice == self.TARGET_SELECT_CANCEL:
            return

        start_dir = self.get_resolve_start_dir(2)
        if choice == self.TARGET_SELECT_FILE:
            file_path, _ = QFileDialog.getOpenFileName(self, "ファイル選択", start_dir)
            if file_path:
                self.txt_arg2.setText(os.path.normpath(file_path))
        elif choice == self.TARGET_SELECT_FOLDER:
            dir_path = QFileDialog.getExistingDirectory(self, "フォルダ選択", start_dir)
            if dir_path:
                self.txt_arg2.setText(os.path.normpath(dir_path))

    def browse_arg3_file(self):
        choice = self.select_target_type()
        if choice == self.TARGET_SELECT_CANCEL:
            return

        start_dir = self.get_resolve_start_dir(3)
        if choice == self.TARGET_SELECT_FILE:
            file_path, _ = QFileDialog.getOpenFileName(self, "ファイル選択", start_dir)
            if file_path:
                self.txt_arg3.setText(os.path.normpath(file_path))
        elif choice == self.TARGET_SELECT_FOLDER:
            dir_path = QFileDialog.getExistingDirectory(self, "フォルダ選択", start_dir)
            if dir_path:
                self.txt_arg3.setText(os.path.normpath(dir_path))

    def reload_recipes_list(self):
        # 現在の選択状態（レシピのパス）を記憶
        current_selection = ""
        selected = self.lst_recipes.selectedItems()
        if selected:
            current_selection = selected[0].data(Qt.UserRole)

        self.lst_recipes.clear()
        self.lst_history.clear()
        self.txt_target.clear()
        recipe_dir = self.txt_recipe_dir.text()
        if not os.path.exists(recipe_dir): return
        for file in os.listdir(recipe_dir):
            if file.endswith(".json"):
                full_path = os.path.join(recipe_dir, file)
                try:
                    with open(full_path, "r", encoding="utf-8-sig") as f:
                        recipe_data = json.load(f)
                        recipe_name = recipe_data.get("recipe_name")
                        if not recipe_name:
                            continue
                except Exception as e:
                    self.log(f"レシピ読み込み失敗 ({file}): {str(e)}")
                    continue
                display_name = recipe_name
                item = QListWidgetItem(display_name)
                item.setData(Qt.UserRole, full_path)
                self.lst_recipes.addItem(item)
        
        # 記憶していたレシピを再選択
        if current_selection:
            for i in range(self.lst_recipes.count()):
                item = self.lst_recipes.item(i)
                if item.data(Qt.UserRole) == current_selection:
                    item.setSelected(True)
                    self.lst_recipes.scrollToItem(item)
                    break

        self.log(f"レシピを {self.lst_recipes.count()} 件読み込みました。")

    def on_recipe_selected(self):
        selected = self.lst_recipes.selectedItems()
        if selected:
            path = selected[0].data(Qt.UserRole)
            self.log(f"選択中のレシピ: {selected[0].text()}")
            try:
                with open(path, "r", encoding="utf-8-sig") as f:
                    data = json.load(f)
                self.print_recipe_summary(data)
            except Exception as e:
                self.log(f"レシピ詳細の読み込みに失敗しました: {str(e)}")
            self.resolve_target_path()
            self.reload_history_list()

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
            with open(selected[0].data(Qt.UserRole), "r", encoding="utf-8-sig") as f:
                raw = f.read()
            for i, base_tag in enumerate(["M", "S1", "S2"], 1):
                # {S1} などの基本タグか、{S1[1]} などのインデックス指定タグが含まれているかチェック
                # pattern例: \{{S1(?:\[\d+\])?\}}
                pattern = rf"\{{{base_tag}(?:\[\d+\])?\}}"
                has = bool(re.search(pattern, raw))
                
                txt_field = getattr(self, f"txt_arg{i}")
                if not has:
                    txt_field.clear()
                txt_field.setEnabled(has)
                getattr(self, f"btn_file{i}").setEnabled(has)
                txt_field.setPlaceholderText("入力が必要" if has else "引数なし")
            data = json.loads(raw)
            args = [self.txt_arg1.text().split(",")[0].strip(), self.txt_arg2.text().strip(), self.txt_arg3.text().strip()]
            resolved = self.replace_placeholders(data.get("target_root", ""), args)
            self.txt_target.setText(os.path.normpath(resolved) if resolved else "")
        except Exception as e:
            self.log(f"ターゲットパス解析エラー: {str(e)}")

    def print_recipe_summary(self, recipe_data):
        def highlight_args(text):
            text = str(text)
            # {M}, {S1}, {S2} の基本ハイライト
            text = text.replace("{M}", '<b style="color: #007bff;">{M}</b>')
            text = text.replace("{S1}", '<b style="color: #007bff;">{S1}</b>')
            text = text.replace("{S2}", '<b style="color: #007bff;">{S2}</b>')
            
            # {S1[n]}, {S2[n]} のハイライト対応
            def replacer(match):
                return f'<b style="color: #007bff;">{match.group(0)}</b>'
            
            # 数字のみを対象にハイライト
            text = re.sub(r"\{(S1|S2)\[(\d+)\]\}", replacer, text)
            return text

        def format_action(i, name, backup=True):
            suffix = "" if backup else " <font color='red'>※復元不能</font>"
            return f'<b style="color: #FF8C00;">{i}. [{name}]</b>{suffix}'

        summary_lines = []

        desc = recipe_data.get("description")
        if desc:
            summary_lines.append("<b>【レシピ概要】</b>")
            summary_lines.append(str(desc))
            summary_lines.append("")

        target_root = recipe_data.get("target_root", "")
        if target_root:
            summary_lines.append("<b>【適用先】</b>")
            summary_lines.append(f" {highlight_args(target_root)}")
            summary_lines.append("")

        summary_lines.append("<b>【予定されている処理ステップ】</b>")
        steps = recipe_data.get("steps", [])
        if not steps:
            summary_lines.append("・ 処理ステップは定義されていません。")
        else:
            for i, step in enumerate(steps, 1):
                action = step.get("action")
                backup = step.get("backup", True)

                if action == "sync_directory":
                    src = step.get("source") or step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {format_action(i, 'フォルダ同期', backup)} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "copy_file":
                    src = step.get("source") or step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {format_action(i, 'ファイルコピー', backup)} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "delete":
                    target = step.get("target_relative", "")
                    summary_lines.append(f" {format_action(i, '削除', backup)} {highlight_args(target)}")
                elif action == "rename":
                    src = step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {format_action(i, '名前変更', backup)} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "move":
                    src = step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {format_action(i, '切り取り', backup)} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "text_replace":
                    target = step.get("target_file", "")
                    summary_lines.append(f" {format_action(i, '文字列置換', backup)} {highlight_args(target)}")
                    replacements = step.get("replacements", [])
                    for find_str, replace_str in replacements:
                        find_disp = str(find_str).replace("\n", "\\n")
                        replace_disp = str(replace_str).replace("\n", "\\n")
                        summary_lines.append(
                            f'&nbsp;&nbsp;&nbsp;&nbsp;└ "{highlight_args(find_disp)}" ➔ "{highlight_args(replace_disp)}"'
                        )
                elif action == "text_append":
                    target = step.get("target_file", "")
                    text = str(step.get("text", "")).replace("\n", "\\n")
                    summary_lines.append(f' {format_action(i, "テキスト追記", backup)} {highlight_args(target)}: "{text}"')
                else:
                    summary_lines.append(f" {format_action(i, '不明処理', backup)} {highlight_args(action or '')}")

        self.txt_desc.setHtml("<br>".join(summary_lines))

    def toggle_description(self):
        vis = not self.txt_desc.isVisible()
        self.txt_desc.setVisible(vis)
        self.btn_toggle_desc.setText("▼ 折りたたむ" if vis else "▶ レシピ説明を表示")

    def on_history_selected(self):
        """履歴アイテムの選択状態が変わった際、引数セットを入力欄に復元またはマージする"""
        items = self.lst_history.selectedItems()
        if not items:
            return

        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes or not os.path.exists(self.master_meta_file):
            return
            
        try:
            with open(selected_recipes[0].data(Qt.UserRole), "r", encoding="utf-8-sig") as f:
                name = json.load(f).get("recipe_name")
            with open(self.master_meta_file, "r", encoding="utf-8-sig") as f:
                history = json.load(f).get("recipes", {}).get(name, {}).get("history", {})

            if len(items) == 1:
                # 単一選択: 全引数を復元
                history_id = items[0].data(Qt.UserRole)
                entry = history.get(history_id)
                if entry and "args_list" in entry:
                    args = entry["args_list"]
                    if len(args) >= 1: self.txt_arg1.setText(args[0])
                    if len(args) >= 2: self.txt_arg2.setText(args[1])
                    if len(args) >= 3: self.txt_arg3.setText(args[2])
                    self.log(f"履歴 {history_id} から引数を復元しました。")
            else:
                # 複数選択: メイン引数のみマージ、サブはクリア
                main_args = []
                for it in items:
                    h_id = it.data(Qt.UserRole)
                    ent = history.get(h_id)
                    if ent and "args_list" in ent and len(ent["args_list"]) >= 1:
                        val = ent["args_list"][0].strip()
                        if val and val not in main_args:
                            main_args.append(val)
                
                self.txt_arg1.setText(",".join(main_args))
                self.txt_arg2.clear()
                self.txt_arg3.clear()
                self.log(f"複数履歴（{len(items)}件）からメイン引数をマージしました。")
        except Exception as e:
            self.log(f"履歴復元エラー: {str(e)}")

    def reload_history_list(self):
        self.lst_history.clear()
        selected = self.lst_recipes.selectedItems()
        if not selected or not os.path.exists(self.master_meta_file): return
        try:
            with open(selected[0].data(Qt.UserRole), "r", encoding="utf-8-sig") as f:
                name = json.load(f).get("recipe_name")
            with open(self.master_meta_file, "r", encoding="utf-8-sig") as f:
                history = json.load(f).get("recipes", {}).get(name, {}).get("history", {})
            for h_id, entry in sorted(history.items(), reverse=True):
                widget = QWidget()
                widget.setFixedHeight(80)
                layout = QVBoxLayout(widget)
                layout.setContentsMargins(10, 4, 10, 4)
                layout.setSpacing(0)

                # バックアップの存在チェック（赤字判定用）
                backup_missing = False
                for b_path in (entry.get("backups") or {}).values():
                    if b_path != "__NEW_FILE__" and not os.path.exists(b_path):
                        backup_missing = True
                        break

                args_list = entry.get("args_list", [])
                if args_list:
                    # メイン引数を取得
                    main_arg = self.format_history_argument(args_list[0]) if len(args_list) > 0 else ""
                    # サブ引数を取得
                    subs = [self.format_history_argument(args_list[i]) for i in range(1, len(args_list)) if str(args_list[i] or "").strip()]
                    
                    if not main_arg.strip():
                        display_text = "引数なし"
                    else:
                        display_text = main_arg
                        for s in subs:
                            display_text += f"({s})"
                else:
                    raw_argument = str(entry.get("argument") or "")
                    parts = [p.strip() for p in raw_argument.split(",") if p.strip()]
                    if not parts:
                        display_text = "引数なし"
                    else:
                        main_arg = self.format_history_argument(parts[0])
                        subs = [self.format_history_argument(p) for p in parts[1:]]
                        display_text = main_arg
                        for s in subs:
                            display_text += f"({s})"
                
                lbl_arg = QLabel(display_text)
                lbl_arg.setStyleSheet("font-weight: bold;")
                lbl_target = QLabel(f"場所: {entry.get('target_root')}")
                if backup_missing:
                    lbl_target.setStyleSheet("font-size: 10px; color: #dc3545;")
                else:
                    lbl_target.setStyleSheet("font-size: 10px; color: #007bff;")
                lbl_id = QLabel(h_id)
                lbl_id.setStyleSheet("font-size: 9px; color: #888; margin-top: -8px;")
                layout.addWidget(lbl_arg); layout.addWidget(lbl_target); layout.addWidget(lbl_id)
                item = QListWidgetItem()
                item.setData(Qt.UserRole, h_id)
                item.setSizeHint(QSize(200, 80))
                self.lst_history.addItem(item)
                self.lst_history.setItemWidget(item, widget)
        except Exception as e:
            self.log(f"履歴読み込みエラー: {str(e)}")

    def log(self, text):
        self.txt_log.appendPlainText(f"[{datetime.now().strftime('%H:%M:%S')}] {text}")

    def replace_placeholders(self, t, args):
        padded = list(args) + [""] * (3 - len(args))
        
        def replacer(match):
            tag = match.group(1)  # S1 or S2
            idx_str = match.group(2)
            
            # S1 or S2
            arg_idx = 1 if tag == "S1" else 2
            val = padded[arg_idx]
            
            try:
                idx = int(idx_str)
                if idx <= 0:
                    return match.group(0)  # [0]などは無視
                
                parts = [v.strip() for v in val.split(",")]
                if idx > len(parts):
                    raise ValueError(f"サブ引数 {tag} のインデックス指定が範囲外です (指定: {idx}, 実際: {len(parts)})")
                return parts[idx - 1]
            except (ValueError, TypeError) as e:
                if isinstance(e, ValueError) and "インデックス指定が範囲外" in str(e):
                    raise e
                return match.group(0) # 数字以外などは無視

        # 先に {S1[n]} {S2[n]} を処理
        res = re.sub(r"\{(S1|S2)\[(\d+)\]\}", replacer, t)
        
        # 次に通常の {M}, {S1}, {S2} を処理
        res = res.replace("{M}", padded[0]).replace("{S1}", padded[1]).replace("{S2}", padded[2])
        return res

    def prune_recipe_metadata(self, master, recipe_name):
        recipes = master.get("recipes", {})
        recipe_entry = recipes.get(recipe_name)
        if not recipe_entry:
            return

        for target, bak_map in list(recipe_entry.get("initial_backups", {}).items()):
            for rel, bak_path in list(bak_map.items()):
                if not bak_path or not os.path.exists(bak_path):
                    bak_map.pop(rel, None)
            if not bak_map:
                recipe_entry.get("initial_backups", {}).pop(target, None)

        if not recipe_entry.get("history"):
            recipe_entry.pop("history", None)
        if not recipe_entry.get("initial_backups"):
            recipe_entry.pop("initial_backups", None)
        if not recipe_entry:
            recipes.pop(recipe_name, None)

    def save_master_metadata(self, master):
        if master.get("recipes"):
            with open(self.master_meta_file, "w", encoding="utf-8-sig") as f:
                json.dump(master, f, ensure_ascii=False, indent=2)
            return False

        if os.path.exists(self.master_meta_file):
            os.remove(self.master_meta_file)
        return True

    def shorten_display_path(self, path_text):
        normalized = os.path.normpath(str(path_text or ""))
        if not normalized:
            return ""
        tail = os.path.basename(normalized)
        if not tail:
            tail = os.path.basename(os.path.dirname(normalized))
        return f".../{tail}" if tail else normalized

    def format_history_argument(self, arg_text):
        value = str(arg_text or "").strip()
        if not value:
            return ""
        if any(sep in value for sep in ("\\", "/")) or os.path.isabs(value):
            return self.shorten_display_path(value)
        return value

    def cleanup_missing_backup_reference(self, recipe_entry, target, rel):
        bak_map = recipe_entry.get("initial_backups", {}).get(target, {})
        bak_map.pop(rel, None)
        if not bak_map:
            recipe_entry.get("initial_backups", {}).pop(target, None)

    def ensure_backup_reference(self, recipe_entry, target, rel, full_path, history_backups, new_backup_keys):
        if not rel or not os.path.exists(full_path):
            return None

        bak_map = recipe_entry.setdefault("initial_backups", {}).setdefault(target, {})
        bak_path = bak_map.get(rel)
        expected_path = full_path + (".orig_dir" if os.path.isdir(full_path) else ".orig")

        if not bak_path:
            bak_path = expected_path
            bak_map[rel] = bak_path
            new_backup_keys.append((target, rel))

        if not os.path.exists(bak_path):
            if os.path.isdir(full_path):
                shutil.copytree(full_path, bak_path)
            else:
                shutil.copy2(full_path, bak_path)

        history_backups[rel] = bak_path
        return bak_path

    def get_history_backup_map(self, recipe_entry, entry):
        backups = {}

        for rel, bak_path in (entry.get("backups") or {}).items():
            if rel and bak_path:
                backups[rel] = bak_path

        if backups:
            return backups

        target = entry.get("target_root")
        target_backups = recipe_entry.get("initial_backups", {}).get(target, {})
        for rel in entry.get("affected_files", []):
            bak_path = target_backups.get(rel)
            if bak_path:
                backups[rel] = bak_path
        return backups

    def find_duplicate_history_ids(self, recipe_entry, main_arg, target):
        duplicate_ids = []
        if not main_arg:
            return duplicate_ids

        for history_id, entry in recipe_entry.get("history", {}).items():
            args_list = entry.get("args_list", [])
            entry_main_arg = str(args_list[0]).strip() if args_list else ""
            if entry_main_arg != main_arg:
                continue
            if os.path.normpath(str(entry.get("target_root") or "")) != target:
                continue
            duplicate_ids.append(history_id)

        duplicate_ids.sort(reverse=True)
        return duplicate_ids

    def restore_affected_files(self, target, affected_files, backup_map):
        """物理的なファイル復元処理の共通ロジック"""
        for rel in affected_files:
            full = os.path.join(target, rel)
            bak_path = backup_map.get(rel)
            
            if bak_path == "__NEW_FILE__":
                if os.path.exists(full):
                    if os.path.isdir(full):
                        shutil.rmtree(full)
                    else:
                        os.remove(full)
                self.log(f"    - [削除] 新規作成された {rel}")
            elif bak_path and os.path.exists(bak_path):
                # 既存の(中途半端な)ファイルを削除してバックアップから書き戻し
                if os.path.exists(full):
                    if os.path.isdir(full):
                        shutil.rmtree(full)
                    else:
                        os.remove(full)
                
                if os.path.isdir(bak_path):
                    shutil.copytree(bak_path, full)
                    # 履歴からの復元の場合はバックアップを消す必要があるが、
                    # このメソッドは物理操作のみを行い、後始末は呼び出し側に任せる
                else:
                    shutil.copy2(bak_path, full)
                self.log(f"    - [復旧] {rel}")
            else:
                self.log(f"    - [スキップ] {rel} (復元手段なし)")

    def restore_history_entry(self, master, recipe_name, history_id, log_summary=True):
        recipe_entry = master.get("recipes", {}).get(recipe_name)
        if not recipe_entry:
            return False

        entry = recipe_entry.get("history", {}).get(history_id)
        if not entry:
            return False

        target = entry.get("target_root")
        if not target:
            raise ValueError(f"履歴 {history_id} に target_root がありません。")

        self.log("----------------------------------------")
        self.log(f"履歴 {history_id} の部分復元を開始...")

        history_backups = self.get_history_backup_map(recipe_entry, entry)
        
        # 物理復元処理の呼び出し
        self.restore_affected_files(target, entry.get("affected_files", []), history_backups)
        
        # 履歴固有の後始末（バックアップファイルの削除など）
        for rel in entry.get("affected_files", []):
            bak_path = history_backups.get(rel)
            if bak_path and bak_path != "__NEW_FILE__" and os.path.exists(bak_path):
                if os.path.isdir(bak_path):
                    shutil.rmtree(bak_path)
                else:
                    os.remove(bak_path)
            self.cleanup_missing_backup_reference(recipe_entry, target, rel)

        recipe_entry["history"].pop(history_id, None)

        # 【追加】他の履歴で使われていないバックアップを initial_backups から削除
        target_backups = recipe_entry.get("initial_backups", {}).get(target, {})
        if target_backups:
            # 現在残っている全履歴で使用されているバックアップを収集
            still_used_backups = set()
            for h_id, h_ent in recipe_entry.get("history", {}).items():
                if h_ent.get("target_root") == target:
                    for bak_path in (h_ent.get("backups") or {}).values():
                        if bak_path and bak_path != "__NEW_FILE__":
                            still_used_backups.add(os.path.normpath(bak_path))
            
            # どの履歴からも使われなくなったバックアップを削除
            for rel, bak_path in list(target_backups.items()):
                norm_bak = os.path.normpath(bak_path)
                if norm_bak not in still_used_backups:
                    if os.path.exists(bak_path):
                        if os.path.isdir(bak_path):
                            shutil.rmtree(bak_path)
                        else:
                            os.remove(bak_path)
                    target_backups.pop(rel, None)
            
            if not target_backups:
                recipe_entry.get("initial_backups", {}).pop(target, None)

        self.prune_recipe_metadata(master, recipe_name)

        if log_summary:
            self.log(f"➔ 履歴 {history_id} を取り消しました。")
        return True

    def run_patch(self):
        selected = self.lst_recipes.selectedItems()
        if not selected:
            QMessageBox.warning(self, "警告", "レシピを選択してください。")
            return
        recipe_path = selected[0].data(Qt.UserRole)
        try:
            with open(recipe_path, "r", encoding="utf-8-sig") as f:
                raw = f.read()
            data = json.loads(raw)
            name = data.get("recipe_name")
            if not name:
                raise ValueError("recipe_name が未定義です。")

            has_m = "{M}" in raw
            has_s1 = "{S1}" in raw
            has_s2 = "{S2}" in raw

            val1_list = [v.strip() for v in self.txt_arg1.text().split(",")] or [""]
            val2 = self.txt_arg2.text().strip()
            val3 = self.txt_arg3.text().strip()

            if has_m and not val1_list[0]:
                QMessageBox.warning(self, "警告", "メイン引数 {M} の入力が必要です。")
                return
            if has_s1 and not val2:
                QMessageBox.warning(self, "警告", "サブ引数 1 {S1} の入力が必要です。")
                return
            if has_s2 and not val3:
                QMessageBox.warning(self, "警告", "サブ引数 2 {S2} の入力が必要です。")
                return

            if os.path.exists(self.master_meta_file):
                with open(self.master_meta_file, "r", encoding="utf-8-sig") as f:
                    master = json.load(f)
            else:
                master = {"recipes": {}}

            recipe_entry = master["recipes"].setdefault(name, {"history": {}, "initial_backups": {}})
            self.log("----------------------------------------")
            self.log(f"一括パッチ適用処理を開始します (全 {len(val1_list)} 件)...")

            success_count = 0
            failures = []

            for v1 in val1_list:
                args = [v1, val2, val3]
                display_args = ", ".join(filter(None, args))
                target = os.path.normpath(self.replace_placeholders(data.get("target_root", ""), args))
                if not target or target == ".":
                    self.log(f"❌ エラー [{v1 or '個別適用'}]: ターゲットフォルダのパス解決に失敗しました。")
                    failures.append((v1 or "個別適用", "ターゲットフォルダのパス解決失敗"))
                    continue

                recipe = json.loads(self.replace_placeholders(raw, [json.dumps(a, ensure_ascii=False)[1:-1] for a in args]))
                encoding = recipe.get("encoding", "shift_jis")
                self.log(f"➢ [{v1 or '個別適用'}] 適用先: {target}")

                try:
                    duplicate_history_ids = self.find_duplicate_history_ids(recipe_entry, v1, target) if has_m else []
                    if duplicate_history_ids:
                        self.log(f"  [再適用] Main引数 {v1} の既存履歴を {len(duplicate_history_ids)} 件復元してから適用します。")
                        for duplicate_history_id in duplicate_history_ids:
                            self.restore_history_entry(master, name, duplicate_history_id, log_summary=False)
                        self.log(f"  [再適用] Main引数 {v1} の既存履歴の復元が完了しました。")
                        recipe_entry = master.setdefault("recipes", {}).setdefault(name, {"history": {}, "initial_backups": {}})
                except Exception as restore_error:
                    self.log(f"❌ エラー [{v1 or '個別適用'}]: 既存履歴の復元に失敗しました: {restore_error}")
                    failures.append((v1 or "個別適用", f"既存履歴の復元失敗: {restore_error}"))
                    continue

                base_id = f"PATCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                seq = 0
                while True:
                    h_id = f"{base_id}_{seq:02d}"
                    if h_id not in recipe_entry["history"]:
                        break
                    seq += 1

                affected = []
                history_backups = {}
                new_backup_keys = []

                try:
                    for step in recipe.get("steps", []):
                        act = step.get("action")
                        backup_enabled = step.get("backup", True)
                        rel_paths = [step.get(k) for k in ["destination_relative", "target_relative", "source_relative", "target_file"] if step.get(k)]

                        if backup_enabled:
                            for rel in rel_paths:
                                if history_backups.get(rel) == "__NEW_FILE__":
                                    continue
                                full = os.path.join(target, rel)
                                self.ensure_backup_reference(recipe_entry, target, rel, full, history_backups, new_backup_keys)

                        dest = os.path.join(target, step.get("destination_relative", ""))
                        if act == "copy_directory":
                            src = step.get("source")
                            if not src and step.get("source_relative"):
                                src = os.path.join(target, step.get("source_relative"))
                            
                            if not src or not os.path.exists(src):
                                raise FileNotFoundError(f"ソース不在: {src}")
                            
                            is_new = not os.path.exists(dest)
                            if os.path.exists(dest):
                                shutil.rmtree(dest)
                            
                            shutil.copytree(src, dest)
                            rel_dest = step.get("destination_relative")
                            affected.append(rel_dest)
                            if is_new:
                                history_backups[rel_dest] = "__NEW_FILE__"
                            self.log(f"  [同期] {rel_dest} 完了")
                        elif act == "copy_file":
                            src = step.get("source")
                            if not src and step.get("source_relative"):
                                src = os.path.join(target, step.get("source_relative"))

                            if not src or not os.path.exists(src):
                                raise FileNotFoundError(f"ソース不在: {src}")
                            
                            is_new = not os.path.exists(dest)
                            os.makedirs(os.path.dirname(dest), exist_ok=True)
                            
                            if os.path.isdir(src):
                                # フォルダの場合はマージコピー (既存を消さない)
                                shutil.copytree(src, dest, dirs_exist_ok=True)
                            else:
                                # ファイルの場合は通常の上書きコピー
                                shutil.copy2(src, dest)
                                
                            rel_dest = step.get("destination_relative")
                            affected.append(rel_dest)
                            if is_new:
                                history_backups[rel_dest] = "__NEW_FILE__"
                            self.log(f"  [コピー] {rel_dest} 完了")
                        elif act == "delete":
                            rel_target = step.get("target_relative")
                            t_path = os.path.join(target, rel_target)
                            if not os.path.exists(t_path):
                                self.log(f"  [スキップ] 削除対象不在: {rel_target}")
                                continue
                            if os.path.isdir(t_path):
                                shutil.rmtree(t_path)
                            else:
                                os.remove(t_path)
                            affected.append(rel_target)
                            self.log(f"  [削除] {rel_target} 完了")
                        elif act in ["rename", "move"]:
                            rel_src = step.get("source_relative")
                            rel_dst = step.get("destination_relative")
                            s_path = os.path.join(target, rel_src)
                            d_path = os.path.join(target, rel_dst)
                            if not os.path.exists(s_path):
                                raise FileNotFoundError(f"対象不在: {rel_src}")

                            src_is_new = history_backups.get(rel_src) == "__NEW_FILE__"
                            if src_is_new:
                                history_backups.pop(rel_src, None)
                                history_backups[rel_dst] = "__NEW_FILE__"
                            else:
                                self.ensure_backup_reference(recipe_entry, target, rel_dst, d_path, history_backups, new_backup_keys)

                            os.makedirs(os.path.dirname(d_path), exist_ok=True)
                            if os.path.exists(d_path):
                                if os.path.isdir(d_path):
                                    shutil.rmtree(d_path)
                                else:
                                    os.remove(d_path)
                            if act == "rename":
                                os.rename(s_path, d_path)
                                self.log(f"  [改名] {rel_src} -> {rel_dst}")
                            else:
                                shutil.move(s_path, d_path)
                                self.log(f"  [移動] {rel_src} -> {rel_dst} 完了")
                            affected.extend([rel_src, rel_dst])
                        elif act == "text_replace":
                            rel_target = step.get("target_file")
                            t_path = os.path.join(target, rel_target)
                            if not os.path.exists(t_path):
                                raise FileNotFoundError(f"ファイル不在: {rel_target}")
                            
                            content = None
                            used_enc = encoding
                            for enc in [encoding, "utf-8-sig", "utf-16", "shift_jis"]:
                                try:
                                    with open(t_path, "r", encoding=enc, newline="") as f:
                                        content = f.read()
                                    used_enc = enc
                                    break
                                except UnicodeDecodeError:
                                    continue
                            
                            if content is None:
                                raise ValueError(f"ファイルの読み込みに失敗しました (対応外の文字コード): {rel_target}")

                            original_content = content
                            any_match = False
                            for f_s, r_s in step.get("replacements", []):
                                if step.get("regex"):
                                    content, count = re.subn(f_s, r_s, content)
                                    if count > 0:
                                        any_match = True
                                else:
                                    count = content.count(f_s)
                                    if count > 0:
                                        any_match = True
                                        content = content.replace(f_s, r_s)

                            if not any_match:
                                first_f_s = step.get("replacements", [[""]])[0][0]
                                raise ValueError(f"置換対象不在: '{first_f_s}' ({rel_target})")

                            if content == original_content:
                                self.log(f"  ⚠️ [スキップ] すでに適用済み(内容に変更なし): ({rel_target})")
                            else:
                                with open(t_path, "w", encoding=used_enc, newline="") as f:
                                    f.write(content)
                                affected.append(rel_target)
                                self.log(f"  [置換] {rel_target} 完了 ({used_enc})")
                        elif act == "text_append":
                            rel_target = step.get("target_file")
                            t_path = os.path.join(target, rel_target)
                            if not os.path.exists(t_path):
                                raise FileNotFoundError(f"ファイル不在: {rel_target}")
                            
                            # 文字コードの自動判別試行
                            content = None
                            used_enc = encoding
                            for enc in [encoding, "utf-8-sig", "utf-16", "shift_jis"]:
                                try:
                                    with open(t_path, "r", encoding=enc, newline="") as f:
                                        content = f.read()
                                    used_enc = enc
                                    break
                                except UnicodeDecodeError:
                                    continue
                            
                            if content is None:
                                raise ValueError(f"ファイルの読み込みに失敗しました (対応外の文字コード): {rel_target}")

                            # 追記処理 (メモリ上で結合)
                            append_text = step.get("text", "")
                            eol = "\r\n" if "\r\n" in content else "\n"
                            if content and not content.endswith(eol):
                                content += eol
                            content += append_text

                            with open(t_path, "w", encoding=used_enc, newline="") as f:
                                f.write(content)
                            affected.append(rel_target)
                            self.log(f"  [追記] {rel_target} 完了 ({used_enc})")

                    recipe_entry["history"][h_id] = {
                        "timestamp": datetime.now().isoformat(),
                        "args_list": args,
                        "target_root": target,
                        "affected_files": list(dict.fromkeys(affected)),
                        "backups": history_backups
                    }
                    self.log(f"➔ [{v1 or '個別適用'}] パッチ適用完了。")
                    success_count += 1
                except Exception as e_inner:
                    self.log(f"❌ エラー [{v1 or '個別適用'}]: {str(e_inner)}")
                    self.log(f"  [復旧中] 失敗したため、この回の変更を可能な限り元に戻します...")
                    
                    try:
                        # 物理的な復旧処理の共通呼び出し
                        # バックアップの有無に関わらず、操作した全ファイルを逆順(最新から)でチェック
                        self.restore_affected_files(target, list(dict.fromkeys(reversed(affected))), history_backups)
                        
                        # initial_backups の後始末 (この回で新しく作ったバックアップを消す)
                        for backup_target, rel in reversed(new_backup_keys):
                            bak_map = recipe_entry.get("initial_backups", {}).get(backup_target, {})
                            bak_path = bak_map.get(rel)
                            if bak_path and os.path.exists(bak_path):
                                if os.path.isdir(bak_path):
                                    shutil.rmtree(bak_path)
                                else:
                                    os.remove(bak_path)
                            bak_map.pop(rel, None)
                            if not bak_map:
                                recipe_entry.get("initial_backups", {}).pop(backup_target, None)
                        
                        self.log(f"  [復旧完了] ターゲットの状態を可能な限り戻しました。")
                    except Exception as e_rollback:
                        self.log(f"⚠️ 復旧中にさらなるエラーが発生しました: {str(e_rollback)}")

                    failures.append((v1 or "個別適用", str(e_inner)))

            self.prune_recipe_metadata(master, name)
            metadata_deleted = self.save_master_metadata(master)
            if metadata_deleted:
                self.log("履歴が空になったため、管理メタデータを削除しました。")

            if not failures:
                self.txt_arg1.clear()
                self.txt_arg2.clear()
                self.txt_arg3.clear()
            self.reload_history_list()
            QApplication.processEvents()

            if failures:
                fail_msgs = "\n".join([f"・{val}: {err}" for val, err in failures])
                QMessageBox.warning(
                    self,
                    "適用完了 (一部失敗あり)",
                    f"一括パッチ適用処理が完了しました。\n\n成功件数: {success_count}件\n失敗件数: {len(failures)}件\n\n失敗した詳細情報:\n{fail_msgs}"
                )
            else:
                QMessageBox.information(self, "完了", f"パッチ適用が完了しました。\n総適用数: {success_count}件")
        except Exception as e:
            self.log(f"❌ システムエラー: {str(e)}")
            QMessageBox.critical(self, "エラー", str(e))

    def run_undo_selected(self):
        sel = self.lst_history.selectedItems()
        if not sel:
            QMessageBox.warning(self, "選択なし", "戻したい履歴をリストから選択してください。")
            return
            
        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes:
            return
            
        with open(selected_recipes[0].data(Qt.UserRole), "r", encoding="utf-8-sig") as f:
            name = json.load(f).get("recipe_name")
            
        try:
            with open(self.master_meta_file, "r", encoding="utf-8-sig") as f:
                master = json.load(f)
            
            success_count = 0
            # 複数選択されている場合を考慮してループで処理
            for item in sel:
                h_id = item.data(Qt.UserRole)
                if self.restore_history_entry(master, name, h_id):
                    success_count += 1
            
            if success_count > 0:
                metadata_deleted = self.save_master_metadata(master)
                if metadata_deleted:
                    self.log("➔ 履歴がすべて復元されたため、管理メタデータを自動消去しました。")
                self.reload_history_list()
                QApplication.processEvents()
                QMessageBox.information(self, "完了", f"{success_count}件のパッチを取り消しました。")
        except Exception as e:
            self.log(f"❌ 復元失敗: {str(e)}")
            QMessageBox.critical(self, "エラー", str(e))

    def run_rollback(self):
        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes or not os.path.exists(self.master_meta_file):
            QMessageBox.warning(self, "復元不可", "管理データが見つかりません。")
            return
        with open(selected_recipes[0].data(Qt.UserRole), "r", encoding="utf-8-sig") as f:
            name = json.load(f).get("recipe_name")
        if not name:
            QMessageBox.warning(self, "復元不可", "レシピ名が取得できません。")
            return

        if QMessageBox.question(self, "確認", f"レシピ {name} の全変更を破棄しますか？") != QMessageBox.Yes:
            return
        self.log("----------------------------------------")
        self.log(f"レシピ {name} の全復元処理を開始...")
        try:
            with open(self.master_meta_file, "r", encoding="utf-8-sig") as f:
                master = json.load(f)
            recipe_entry = master["recipes"].get(name, {})
            target_histories_by_root = {}
            for history_entry in recipe_entry.get("history", {}).values():
                target_root = history_entry.get("target_root")
                if not target_root:
                    continue
                target_histories_by_root.setdefault(target_root, []).append(history_entry)

            rollback_backups = {}
            for target_root, history_entries in target_histories_by_root.items():
                for history_entry in history_entries:
                    for rel, bak_path in self.get_history_backup_map(recipe_entry, history_entry).items():
                        rollback_backups.setdefault((target_root, rel), bak_path)

            for (target_root, rel), bak in list(rollback_backups.items()):
                full = os.path.join(target_root, rel)
                if bak == "__NEW_FILE__":
                    if os.path.exists(full):
                        if os.path.isdir(full):
                            shutil.rmtree(full)
                        else:
                            os.remove(full)
                    self.log(f"[全復元・削除] 新規作成された {rel} を削除しました。")
                elif os.path.exists(bak):
                    if os.path.exists(full):
                        if os.path.isdir(full):
                            shutil.rmtree(full)
                        else:
                            os.remove(full)
                    if os.path.isdir(bak):
                        shutil.copytree(bak, full)
                        shutil.rmtree(bak)
                    else:
                        shutil.copy2(bak, full)
                        os.remove(bak)
                    self.log(f"[全復元] {target_root} -> {rel} 完了")
                self.cleanup_missing_backup_reference(recipe_entry, target_root, rel)

            hist = recipe_entry.get("history", {})
            for hid in list(hist.keys()):
                del hist[hid]

            self.prune_recipe_metadata(master, name)
            metadata_deleted = self.save_master_metadata(master)
            if metadata_deleted:
                self.log("➔ 管理メタデータが空になったため自動消去しました。")
            self.log("➔ すべて初期状態に戻しました。")
            self.reload_history_list()
            QApplication.processEvents()
            QMessageBox.information(self, "完了", "初期状態に復元しました。")
        except Exception as e:
            self.log(f"❌ 復元失敗: {str(e)}")
            QMessageBox.critical(self, "エラー", str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TripleStagePatchManager()
    window.show()
    sys.exit(app.exec())
