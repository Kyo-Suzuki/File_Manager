import sys
import os
import json
import shutil
import re
from datetime import datetime
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QFileDialog, QPlainTextEdit, QDialog,
                             QGroupBox, QListWidget, QListWidgetItem)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

# ---- OSの警告音を鳴らさない、完全無音・スタイリッシュな独自ダイアログシステム ----
class CustomMessageBox(QDialog):
    Yes = 1
    No = 0
    Ok = 1
    Cancel = 0

    def __init__(self, parent=None, title="通知", message="", icon_type="info", show_cancel=False):
        super().__init__(parent)
        self.setModal(True)
        # 枠なし（フレームレス）かつ透過ウィンドウに設定
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(380, 180)
        
        # ダイアログのタイプ別配色（薄赤 / 薄青）
        if icon_type in ["warning", "critical"]:
            # 薄赤 (Light Red) テーマ
            bg_color = "#fff8f8"
            border_color = "#fbc2c4"
            btn_color = "#f8d7da"
            btn_border = "#f5c2c7"
            btn_text = "#842029"
            btn_hover = "#f1b0b7"
            btn_pressed = "#e89ca5"
            lbl_color = "#5c191e"
            title_color = "#c85a60"
        else:
            # 薄青 (Light Blue) テーマ
            bg_color = "#f4f9ff"
            border_color = "#b6d4fe"
            btn_color = "#e7f1ff"
            btn_border = "#b6d4fe"
            btn_text = "#004085"
            btn_hover = "#cfe2ff"
            btn_pressed = "#bacbe6"
            lbl_color = "#082a5c"
            title_color = "#007bff"

        # 外側レイアウト（余白を0にしてインナーコンテナをフィットさせる）
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        # メインコンテナウィジェット
        self.container = QWidget()
        self.container.setObjectName("container")
        
        # コンテナ側に角丸とボーダーを適用（これで四角いはみ出しが100%消えます）
        self.container.setStyleSheet(f"""
            QWidget#container {{
                background-color: {bg_color};
                border: 2px solid {border_color};
                border-radius: 12px;
            }}
            QLabel {{
                color: {lbl_color};
                font-size: 13px;
                font-family: 'Segoe UI', 'Meiryo', sans-serif;
                font-weight: bold;
            }}
            QPushButton {{
                background-color: {btn_color};
                color: {btn_text};
                border: 1px solid {btn_border};
                border-radius: 4px;
                padding: 8px 20px;
                font-size: 12px;
                font-family: 'Segoe UI', 'Meiryo', sans-serif;
                font-weight: bold;
                min-width: 90px;
            }}
            QPushButton:hover {{
                background-color: {btn_hover};
            }}
            QPushButton:pressed {{
                background-color: {btn_pressed};
            }}
            QPushButton#btn_cancel {{
                background-color: #f8f9fa;
                color: #495057;
                border: 1px solid #ced4da;
            }}
            QPushButton#btn_cancel:hover {{
                background-color: #e2e6ea;
            }}
            QPushButton#btn_cancel:pressed {{
                background-color: #dae0e5;
            }}
        """)
        
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(20, 15, 20, 20)
        layout.setSpacing(12)
        
        # フレームレス用ヘッダータイトル（小さく上部左側に表示）
        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet(f"font-size: 10px; color: {title_color}; font-weight: bold; text-transform: uppercase; border: none;")
        self.lbl_title.setAlignment(Qt.AlignLeft)
        layout.addWidget(self.lbl_title)
        
        # メッセージテキスト
        self.lbl_message = QLabel(message)
        self.lbl_message.setStyleSheet("border: none;")
        self.lbl_message.setWordWrap(True)
        self.lbl_message.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_message, 1)
        
        # ボタンレイアウト
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)
        btn_layout.setAlignment(Qt.AlignCenter)
        
        self.btn_ok = QPushButton("OK")
        self.btn_ok.clicked.connect(self.accept)
        
        if icon_type == "question":
            self.btn_ok.setText("はい")
            
        btn_layout.addWidget(self.btn_ok)
        
        if show_cancel:
            self.btn_cancel = QPushButton("いいえ" if icon_type == "question" else "キャンセル")
            self.btn_cancel.setObjectName("btn_cancel")
            self.btn_cancel.clicked.connect(self.reject)
            btn_layout.addWidget(self.btn_cancel)
            
        layout.addLayout(btn_layout)
        outer_layout.addWidget(self.container)
        
    @staticmethod
    def information(parent, title, message):
        dlg = CustomMessageBox(parent, title, message, icon_type="info")
        dlg.exec()
        
    @staticmethod
    def warning(parent, title, message):
        dlg = CustomMessageBox(parent, title, message, icon_type="warning")
        dlg.exec()
        
    @staticmethod
    def critical(parent, title, message):
        dlg = CustomMessageBox(parent, title, message, icon_type="critical")
        dlg.exec()
        
    @staticmethod
    def question(parent, title, message, buttons=None):
        # 既存コードとの互換性のため Yes/No を返すように設計
        dlg = CustomMessageBox(parent, title, message, icon_type="question", show_cancel=True)
        result = dlg.exec()
        return CustomMessageBox.Yes if result == QDialog.Accepted else CustomMessageBox.No

# 既存コードのQMessageBoxの呼び出しを、無音の独自システムへ一括オーバーライド
QMessageBox = CustomMessageBox

class TripleStagePatchManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ファイルマネージャー")
        self.resize(1000, 750)
        
        # メタデータファイル名定義
        self.META_FILE_NAME = ".patch_meta.json"
        
        self.apply_styles()
        self.init_ui()
        self.log("システムが起動しました。")

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8f9fa;
            }
            QWidget {
                color: #212529;
                font-family: 'Meiryo', 'Segoe UI', sans-serif;
                font-size: 14px;
            }
            QGroupBox {
                border: 1px solid #dee2e6;
                border-radius: 12px;
                margin-top: 20px;
                font-weight: bold;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 10px;
                color: #007bff;
            }
            QLineEdit {
                background-color: #ffffff;
                border: 1px solid #ced4da;
                border-radius: 6px;
                padding: 10px;
                color: #212529;
            }
            QLineEdit:focus {
                border: 2px solid #007bff;
                background-color: #f0f7ff;
            }
            QPushButton {
                background-color: #e9ecef;
                border: 1px solid #dee2e6;
                border-radius: 6px;
                padding: 10px 20px;
                font-weight: bold;
                color: #495057;
            }
            QPushButton:hover {
                background-color: #dee2e6;
            }
            QPushButton#btn_run {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0062ff, stop:1 #00a2ff);
                color: white;
                border: none;
            }
            QPushButton#btn_run:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0052ee, stop:1 #0092ee);
            }
            QPushButton#btn_rollback {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff4b2b, stop:1 #ff416c);
                color: white;
                border: none;
            }
            QPushButton#btn_rollback:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ee3b1b, stop:1 #ee315c);
            }
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 5px;
                outline: none;
            }
            QListWidget::item {
                padding: 12px;
                border-bottom: 1px solid #f1f3f5;
                border-radius: 4px;
                margin: 2px;
            }
            QListWidget::item:selected {
                background-color: #e7f1ff;
                color: #0056b3;
                font-weight: bold;
                border-left: 4px solid #007bff;
            }
            QListWidget::item:hover {
                background-color: #f8f9fa;
            }
            QPlainTextEdit {
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                color: #495057;
                font-family: 'Consolas', 'Meiryo', monospace;
                font-size: 12px;
            }
        """)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # 左カラム: レシピ・履歴選択
        left_column = QVBoxLayout()
        
        recipe_nav_group = QGroupBox("レシピ・適用履歴")
        recipe_nav_layout = QVBoxLayout(recipe_nav_group)

        # 保存先選択
        recipe_dir_label = QLabel("レシピ（型紙）の保存先フォルダ:")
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

        # レシピリスト & 履歴リスト (横並び)
        lists_layout = QHBoxLayout()
        
        recipe_vbox = QVBoxLayout()
        recipe_vbox.addWidget(QLabel("型紙（レシピ）一覧:"))
        self.lst_recipes = QListWidget()
        self.lst_recipes.itemSelectionChanged.connect(self.on_recipe_selected)
        recipe_vbox.addWidget(self.lst_recipes)
        lists_layout.addLayout(recipe_vbox, 1)

        history_vbox = QVBoxLayout()
        history_vbox.addWidget(QLabel("このレシピの適用履歴:"))
        self.lst_history = QListWidget()
        self.lst_history.setStyleSheet("QListWidget { background-color: #f1f3f5; }")
        history_vbox.addWidget(self.lst_history)
        lists_layout.addLayout(history_vbox, 1)
        
        recipe_nav_layout.addLayout(lists_layout)
        
        left_column.addWidget(recipe_nav_group)
        main_layout.addLayout(left_column, 4)

        # 右カラム: 操作と実行
        right_column = QVBoxLayout()

        # 引数入力
        arg_group = QGroupBox("パッチ構成（引数）")
        arg_layout = QVBoxLayout(arg_group)
        
        arg_layout.addWidget(QLabel("注入する引数（スペース区切りで複数指定可）:"))
        self.txt_argument = QLineEdit()
        self.txt_argument.setPlaceholderText("例: aa bb (それぞれ {1}, {2} に対応します)")
        self.txt_argument.setFixedHeight(45)
        self.txt_argument.setStyleSheet("font-size: 18px; font-weight: bold; color: #007bff;")
        self.txt_argument.textChanged.connect(self.resolve_target_path)
        arg_layout.addWidget(self.txt_argument)
        
        right_column.addWidget(arg_group)

        # ターゲットパス（内部保持用、表示はしない）
        self.txt_target = QLineEdit()
        self.txt_target.setVisible(False)

        # アクション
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

        # ログ
        right_column.addWidget(QLabel("実行ログ / 進捗履歴"))
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        right_column.addWidget(self.txt_log)

        main_layout.addLayout(right_column, 3)

    # ---- 共通ロジック：ファイルブラウザ ----
    def browse_recipe_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "レシピ保存先フォルダ選択")
        if dir_path:
            self.txt_recipe_dir.setText(os.path.normpath(dir_path))
            self.reload_recipes_list()

    def reload_recipes_list(self):
        self.lst_recipes.clear()
        self.lst_history.clear()
        self.txt_target.clear()
        recipe_dir = self.txt_recipe_dir.text()
        if not os.path.exists(recipe_dir):
            return
        
        for file in os.listdir(recipe_dir):
            if file.endswith(".json"):
                item = QListWidgetItem(file)
                item.setData(Qt.UserRole, os.path.join(recipe_dir, file))
                self.lst_recipes.addItem(item)
        self.log(f"レシピを {self.lst_recipes.count()} 件読み込みました。")

    def on_recipe_selected(self):
        selected_items = self.lst_recipes.selectedItems()
        if selected_items:
            recipe_file = selected_items[0].text()
            self.log(f"選択中のレシピ: {recipe_file}")
            self.resolve_target_path()

    def resolve_target_path(self):
        """レシピ内のtarget_rootを読み込み、引数を置換して画面に反映する"""
        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes:
            self.txt_target.clear()
            return

        recipe_path = selected_recipes[0].data(Qt.UserRole)
        argument = self.txt_argument.text().strip()

        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_data = json.load(f)
                target_template = recipe_data.get("target_root", "")
            
            # 日本語で分かりやすい処理概要をターミナルに試験出力
            self.print_recipe_summary(recipe_data)
            
            resolved_path = self.replace_placeholders(target_template, argument)
            self.txt_target.setText(os.path.normpath(resolved_path) if resolved_path else "")
            self.reload_history_list()
        except Exception as e:
            self.log(f"ターゲットパス解析エラー: {str(e)}")
            self.txt_target.clear()

    def print_recipe_summary(self, recipe_data):
        """レシピの処理手順を詳細なログ風フォーマットでターミナルに出力する"""
        steps = recipe_data.get("steps", [])
        if not steps:
            print("[情報] 処理手順はありません。")
            return
            
        for step in steps:
            action = step.get("action")
            if action == "copy_directory":
                src = step.get("source") or step.get("source_relative", "")
                dst = step.get("destination_relative", "")
                print(f"[フォルダ同期] {src} -> {dst}")
            elif action == "copy_file":
                src = step.get("source") or step.get("source_relative", "")
                dst = step.get("destination_relative", "")
                print(f"[ファイルコピー] {src} -> {dst}")
            elif action == "delete":
                target = step.get("target_relative", "")
                print(f"[削除] {target}")
            elif action == "rename":
                src = step.get("source_relative", "")
                dst = step.get("destination_relative", "")
                print(f"[名前変更] {src} -> {dst}")
            elif action == "text_replace":
                target = step.get("target_file", "")
                replacements = step.get("replacements", [])
                for find_str, replace_str in replacements:
                    # 改行文字は可視化（\\n）してログの1行に美しく収める
                    find_disp = find_str.replace("\n", "\\n")
                    replace_disp = replace_str.replace("\n", "\\n")
                    print(f"[文字列置換] {target}: \"{find_disp}\" -> \"{replace_disp}\"")
            elif action == "text_append":
                target = step.get("target_file", "")
                text = step.get("text", "").replace("\n", "\\n")
                print(f"[テキスト追記] {target}: \"{text}\"")
            else:
                print(f"[不明処理] {action}")

    def reload_history_list(self):
        """現在のターゲットフォルダにあるメタデータから、選択中レシピの履歴を表示する"""
        target_root = self.txt_target.text()
        self.lst_history.clear()
        
        if not target_root:
            return

        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes:
            return
            
        recipe_path = selected_recipes[0].data(Qt.UserRole)
        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_data = json.load(f)
                recipe_name = recipe_data.get("recipe_name")
        except:
            return

        meta_path = os.path.join(target_root, self.META_FILE_NAME)
        if not os.path.exists(meta_path):
            return

        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                master_meta = json.load(f)
            
            history = master_meta.get("history", {})
            match_count = 0
            for h_id, entry in sorted(history.items(), reverse=True):
                if entry.get("recipe_name") == recipe_name:
                    # 引数を見出しにするフォーマット
                    arg_text = entry.get('argument', '引数なし')
                    display_text = f"【{arg_text}】 ({h_id})"
                    
                    item = QListWidgetItem(display_text)
                    item.setData(Qt.UserRole, h_id) # 内部データとしてIDを保持
                    self.lst_history.addItem(item)
                    match_count += 1
            
            if match_count > 0:
                self.log(f"履歴を {match_count} 件読み込みました。")
        except Exception as e:
            self.log(f"履歴読み込みエラー: {str(e)}")

    def log(self, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.txt_log.appendPlainText(f"[{timestamp}] {text}")

    def replace_placeholders(self, template_str, argument_str):
        """$1 および {1}, {2}... 形式のプレースホルダーを引数リストで置換する"""
        args = argument_str.split()
        result = template_str
        if args:
            # 後方互換性: $1 を {1} のエイリアスとしてサポート
            result = result.replace("$1", args[0])
            for idx, arg in enumerate(args, start=1):
                result = result.replace(f"{{{idx}}}", arg)
        return result

    # ---- コアロジック：パッチ実行・復元エンジン ----
    def run_patch(self):
        target_root = self.txt_target.text()
        argument = self.txt_argument.text().strip()
        
        selected_items = self.lst_recipes.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "レシピを選択してください。")
            return
        if not target_root or not argument:
            QMessageBox.warning(self, "警告", "すべての項目を入力してください。")
            return

        recipe_path = selected_items[0].data(Qt.UserRole)
        history_id = f"PATCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.log("----------------------------------------")
        self.log(f"パッチ適用開始 ID: {history_id}")

        affected_files = [] # 今回触るファイルを記録

        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_raw_str = f.read()
            
            concrete_recipe_str = self.replace_placeholders(recipe_raw_str, argument)
            recipe = json.loads(concrete_recipe_str)
            encoding = recipe.get("encoding", "shift_jis")

            meta_path = os.path.join(target_root, self.META_FILE_NAME)
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as f:
                    master_meta = json.load(f)
            else:
                master_meta = {"history": {}, "initial_backups": {}}

            current_entry = {
                "timestamp": datetime.now().isoformat(),
                "recipe_name": recipe.get("recipe_name"),
                "argument": argument,
                "status": "success",
                "affected_files": []
            }

            for step in recipe.get("steps", []):
                action = step.get("action")
                
                if action == "copy_directory":
                    rel_dst = step.get("destination_relative")
                    src = step.get("source") or step.get("source_relative")
                    dst = os.path.join(target_root, rel_dst)
                    if not src or not os.path.exists(src): raise FileNotFoundError(f"ソース不在: {src}")
                    
                    should_backup = step.get("backup", False)
                    if should_backup and os.path.exists(dst):
                        bak_dir = dst + ".orig_dir"
                        if not os.path.exists(bak_dir):
                            shutil.copytree(dst, bak_dir)
                            master_meta["initial_backups"][rel_dst] = bak_dir
                    
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    if os.path.exists(dst): shutil.rmtree(dst)
                    shutil.copytree(src, dst)
                    affected_files.append(rel_dst)
                    self.log(f"[同期] {rel_dst} 完了")

                elif action == "copy_file":
                    rel_dst = step.get("destination_relative")
                    src = step.get("source") or step.get("source_relative")
                    dst = os.path.join(target_root, rel_dst)
                    if not src or not os.path.exists(src): raise FileNotFoundError(f"ソース不在: {src}")
                    
                    should_backup = step.get("backup", False)
                    if should_backup and os.path.exists(dst):
                        bak_path = dst + ".orig"
                        if not os.path.exists(bak_path):
                            shutil.copy2(dst, bak_path)
                            master_meta["initial_backups"][rel_dst] = bak_path
                    
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    shutil.copy2(src, dst)
                    affected_files.append(rel_dst)
                    self.log(f"[コピー] {rel_dst} 完了")

                elif action == "delete":
                    rel_target = step.get("target_relative")
                    full_target = os.path.join(target_root, rel_target)
                    if not os.path.exists(full_target):
                        self.log(f"[スキップ] 削除対象不在: {rel_target}")
                        continue
                    
                    should_backup = step.get("backup", True)
                    if should_backup:
                        bak_suffix = ".orig_dir" if os.path.isdir(full_target) else ".orig"
                        bak_path = full_target + bak_suffix
                        if not os.path.exists(bak_path):
                            if os.path.isdir(full_target): shutil.copytree(full_target, bak_path)
                            else: shutil.copy2(full_target, bak_path)
                            master_meta["initial_backups"][rel_target] = bak_path
                    
                    if os.path.isdir(full_target): shutil.rmtree(full_target)
                    else: os.remove(full_target)
                    affected_files.append(rel_target)
                    self.log(f"[削除] {rel_target} 完了")

                elif action == "rename":
                    rel_src = step.get("source_relative")
                    rel_dst = step.get("destination_relative")
                    full_src = os.path.join(target_root, rel_src)
                    full_dst = os.path.join(target_root, rel_dst)
                    if not os.path.exists(full_src): raise FileNotFoundError(f"対象不在: {rel_src}")
                    
                    os.rename(full_src, full_dst)
                    affected_files.append(rel_dst) # 復旧時はdstを消すor戻す
                    self.log(f"[改名] {rel_src} -> {rel_dst}")

                elif action == "text_replace":
                    rel_target = step.get("target_file")
                    full_target = os.path.join(target_root, rel_target)
                    if not os.path.exists(full_target): raise FileNotFoundError(f"ファイル不在: {rel_target}")
                    
                    should_backup = step.get("backup", True)
                    if should_backup:
                        bak_path = full_target + ".orig"
                        if not os.path.exists(bak_path):
                            shutil.copy2(full_target, bak_path)
                            master_meta["initial_backups"][rel_target] = bak_path
                    
                    with open(full_target, "r", encoding=encoding, errors="ignore") as f:
                        content = f.read()
                    
                    is_regex = step.get("regex", False)
                    for find_str, replace_str in step.get("replacements", []):
                        if is_regex:
                            content = re.sub(find_str, replace_str, content)
                        else:
                            if find_str not in content:
                                raise ValueError(f"置換対象不在: '{find_str}' ({rel_target})")
                            content = content.replace(find_str, replace_str)
                    
                    with open(full_target, "w", encoding=encoding, newline="") as f:
                        f.write(content)
                    if rel_target not in affected_files: affected_files.append(rel_target)
                    self.log(f"[置換] {rel_target} 完了")

                elif action == "text_append":
                    rel_target = step.get("target_file")
                    text = step.get("text", "")
                    full_target = os.path.join(target_root, rel_target)
                    if not os.path.exists(full_target): raise FileNotFoundError(f"ファイル不在: {rel_target}")
                    
                    should_backup = step.get("backup", True)
                    if should_backup:
                        bak_path = full_target + ".orig"
                        if not os.path.exists(bak_path):
                            shutil.copy2(full_target, bak_path)
                            master_meta["initial_backups"][rel_target] = bak_path
                    
                    with open(full_target, "a", encoding=encoding) as f:
                        f.write("\n" + text)
                    if rel_target not in affected_files: affected_files.append(rel_target)
                    self.log(f"[追記] {rel_target} 完了")

            current_entry["affected_files"] = affected_files
            master_meta["history"][history_id] = current_entry
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(master_meta, f, ensure_ascii=False, indent=2)

            self.log("➔ パッチ適用完了。")
            self.reload_history_list()
            QApplication.processEvents()
            QMessageBox.information(self, "完了", f"パッチを適用しました。\n引数: {argument}")

        except Exception as e:
            self.log(f"❌ エラー: {str(e)}")
            QMessageBox.critical(self, "エラー", f"失敗しました:\n{str(e)}")

    def run_undo_selected(self):
        """選択した履歴に関連するファイルのみを .orig または .orig_dir から戻す"""
        selected_history = self.lst_history.selectedItems()
        if not selected_history:
            QMessageBox.warning(self, "選択なし", "戻したい履歴をリストから選択してください。")
            return

        # 内部データから安全にIDを取得
        history_id = selected_history[0].data(Qt.UserRole)
        if not history_id:
            return

        target_root = self.txt_target.text()
        meta_path = os.path.join(target_root, self.META_FILE_NAME)

        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                master_meta = json.load(f)
            
            entry = master_meta["history"].get(history_id)
            if not entry: return

            affected_files = entry.get("affected_files", [])
            if not affected_files:
                self.log("このパッチに関連するファイル記録がありません。")
            
            self.log("----------------------------------------")
            self.log(f"履歴 {history_id} の部分復元を開始...")

            for rel_path in affected_files:
                full_target = os.path.join(target_root, rel_path)
                # ファイル用とフォルダ用のバックアップパス候補
                bak_path_file = full_target + ".orig"
                bak_path_dir = full_target + ".orig_dir"
                
                restored = False
                
                # フォルダの復元
                if os.path.exists(bak_path_dir):
                    if os.path.exists(full_target): shutil.rmtree(full_target)
                    shutil.copytree(bak_path_dir, full_target)
                    shutil.rmtree(bak_path_dir) # 復元後に退避フォルダを削除
                    restored = True
                
                # ファイルの復元
                elif os.path.exists(bak_path_file):
                    if os.path.exists(full_target):
                        if os.path.isdir(full_target): shutil.rmtree(full_target)
                        else: os.remove(full_target)
                    shutil.copy2(bak_path_file, full_target)
                    os.remove(bak_path_file) # 復元後に退避ファイルを削除
                    restored = True

                if restored:
                    if rel_path in master_meta.get("initial_backups", {}):
                        del master_meta["initial_backups"][rel_path]
                    self.log(f"[復旧] {rel_path} を元に戻し、バックアップを削除しました。")
                else:
                    self.log(f"[スキップ] {rel_path} (バックアップ未作成のためそのまま維持)")

            # 履歴から削除
            if history_id in master_meta["history"]:
                del master_meta["history"][history_id]
            
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(master_meta, f, ensure_ascii=False, indent=2)

            self.log(f"➔ 履歴 {history_id} を取り消しました。")
            self.reload_history_list()
            QApplication.processEvents()
            QMessageBox.information(self, "完了", f"パッチ {history_id} の影響範囲を初期状態に戻しました。")

        except Exception as e:
            self.log(f"❌ 復元失敗: {str(e)}")
            QMessageBox.critical(self, "エラー", f"復元失敗:\n{str(e)}")

    def run_rollback(self):
        target_root = self.txt_target.text()
        meta_path = os.path.join(target_root, self.META_FILE_NAME)

        if not target_root or not os.path.exists(meta_path):
            QMessageBox.warning(self, "復元不可", "管理データが見つかりません。")
            return

        confirm = QMessageBox.question(self, "確認", "すべてのパッチを破棄し、完全に初期状態に戻しますか？", QMessageBox.Yes | QMessageBox.No)
        if confirm != QMessageBox.Yes: return

        self.log("----------------------------------------")
        self.log("全復元処理を開始...")

        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                master_meta = json.load(f)

            for rel_path, bak_path in master_meta.get("initial_backups", {}).items():
                full_target = os.path.join(target_root, rel_path)
                if os.path.exists(bak_path):
                    if os.path.exists(full_target):
                        if os.path.isdir(full_target): shutil.rmtree(full_target)
                        else: os.remove(full_target)
                        
                    if os.path.isdir(bak_path):
                        shutil.copytree(bak_path, full_target)
                        shutil.rmtree(bak_path)
                    else:
                        shutil.copy2(bak_path, full_target)
                        os.remove(bak_path)
                        
                    self.log(f"[全復元] {rel_path} 完了")

            os.remove(meta_path)
            self.log("➔ すべて初期状態に戻しました。")
            self.reload_history_list()
            QApplication.processEvents()
            QMessageBox.information(self, "完了", "すべての変更を破棄し、初期状態に復元しました。")

        except Exception as e:
            self.log(f"❌ 復元失敗: {str(e)}")
            QMessageBox.critical(self, "エラー", f"復元失敗:\n{str(e)}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TripleStagePatchManager()
    window.show()
    sys.exit(app.exec())
