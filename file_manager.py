import sys
import os
import json
import shutil
from datetime import datetime
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QFileDialog, QPlainTextEdit, QMessageBox, 
                             QGroupBox, QListWidget, QListWidgetItem)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

class TripleStagePatchManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TRIPLE STAGE PATCH MANAGER")
        self.resize(1000, 750)
        
        # メタデータファイル名定義
        self.META_FILE_NAME = ".patch_meta.json"
        
        self.apply_styles()
        self.init_ui()
        self.log("システムが起動しました。最新のエンジンがロードされました。")

    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8f9fa;
            }
            QWidget {
                color: #212529;
                font-family: 'Segoe UI', 'Meiryo', sans-serif;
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
                font-family: 'Consolas', monospace;
                font-size: 12px;
            }
        """)


    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)

        # 左カラム: レシピ選択
        left_column = QVBoxLayout()
        
        recipe_nav_group = QGroupBox("RECIPE EXPLORER")
        recipe_nav_layout = QVBoxLayout(recipe_nav_group)

        # 保存先選択
        recipe_dir_label = QLabel("レシピ群フォルダ (Source Directory):")
        recipe_dir_label.setStyleSheet("color: #8b949e; font-size: 11px;")
        recipe_nav_layout.addWidget(recipe_dir_label)
        
        recipe_dir_picker = QHBoxLayout()
        self.txt_recipe_dir = QLineEdit()
        self.txt_recipe_dir.setPlaceholderText("*.init.json の場所...")
        btn_recipe_dir = QPushButton("Open")
        btn_recipe_dir.setFixedWidth(80)
        btn_recipe_dir.clicked.connect(self.browse_recipe_dir)
        recipe_dir_picker.addWidget(self.txt_recipe_dir)
        recipe_dir_picker.addWidget(btn_recipe_dir)
        recipe_nav_layout.addLayout(recipe_dir_picker)

        # レシピリスト
        self.lst_recipes = QListWidget()
        self.lst_recipes.itemSelectionChanged.connect(self.on_recipe_selected)
        recipe_nav_layout.addWidget(self.lst_recipes)
        
        left_column.addWidget(recipe_nav_group)
        main_layout.addLayout(left_column, 2)

        # 右カラム: 設定と実行
        right_column = QVBoxLayout()

        # パス設定
        path_group = QGroupBox("ENVIRONMENT CONFIG")
        path_layout = QVBoxLayout(path_group)

        target_layout = QVBoxLayout()
        target_layout.addWidget(QLabel("ターゲットルート (Target Vehicle):"))
        target_row = QHBoxLayout()
        self.txt_target = QLineEdit()
        btn_target = QPushButton("Browse")
        btn_target.setFixedWidth(80)
        btn_target.clicked.connect(self.browse_target)
        target_row.addWidget(self.txt_target)
        target_row.addWidget(btn_target)
        target_layout.addLayout(target_row)
        path_layout.addLayout(target_layout)

        bank_layout = QVBoxLayout()
        bank_layout.addWidget(QLabel("ファイルバンク (Asset Bank):"))
        bank_row = QHBoxLayout()
        self.txt_bank = QLineEdit()
        btn_bank = QPushButton("Browse")
        btn_bank.setFixedWidth(80)
        btn_bank.clicked.connect(self.browse_bank)
        bank_row.addWidget(self.txt_bank)
        bank_row.addWidget(btn_bank)
        bank_layout.addLayout(bank_row)
        path_layout.addLayout(bank_layout)

        right_column.addWidget(path_group)

        # 引数入力
        arg_group = QGroupBox("PARAMETER INJECTION")
        arg_layout = QVBoxLayout(arg_group)
        self.txt_argument = QLineEdit()
        self.txt_argument.setPlaceholderText("注入する引数 ($1) を入力してください（例: 1002M）")
        self.txt_argument.setFixedHeight(45)
        self.txt_argument.setStyleSheet("font-size: 18px; font-weight: bold; color: #00d4ff;")
        arg_layout.addWidget(self.txt_argument)
        right_column.addWidget(arg_group)

        # アクション
        action_layout = QHBoxLayout()
        self.btn_run = QPushButton("INITIALIZE")
        self.btn_run.setObjectName("btn_run")
        self.btn_run.setFixedHeight(50)
        self.btn_run.clicked.connect(self.run_patch)
        
        self.btn_rollback = QPushButton("ROLLBACK")
        self.btn_rollback.setObjectName("btn_rollback")
        self.btn_rollback.setFixedHeight(50)
        self.btn_rollback.clicked.connect(self.run_rollback)

        action_layout.addWidget(self.btn_run, 2)
        action_layout.addWidget(self.btn_rollback, 1)
        right_column.addLayout(action_layout)

        # ログ
        right_column.addWidget(QLabel("EXECUTION LOG"))
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        right_column.addWidget(self.txt_log)

        main_layout.addLayout(right_column, 3)

    # ---- 共通ロジック：ファイルブラウザ ----
    def browse_target(self):
        dir_path = QFileDialog.getExistingDirectory(self, "ターゲットルート（車両直下）選択")
        if dir_path: self.txt_target.setText(os.path.normpath(dir_path))

    def browse_bank(self):
        dir_path = QFileDialog.getExistingDirectory(self, "ファイルバンク（倉庫）選択")
        if dir_path: self.txt_bank.setText(os.path.normpath(dir_path))

    def browse_recipe_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "レシピ群（タンス）選択")
        if dir_path:
            self.txt_recipe_dir.setText(os.path.normpath(dir_path))
            self.reload_recipes_list()

    def reload_recipes_list(self):
        self.lst_recipes.clear()
        recipe_dir = self.txt_recipe_dir.text()
        if not os.path.exists(recipe_dir):
            return
        
        for file in os.listdir(recipe_dir):
            if file.endswith(".init.json"):
                item = QListWidgetItem(file)
                item.setData(Qt.UserRole, os.path.join(recipe_dir, file))
                self.lst_recipes.addItem(item)
        self.log(f"レシピ群から {self.lst_recipes.count()} 件をロードしました。")

    def on_recipe_selected(self):
        selected_items = self.lst_recipes.selectedItems()
        if selected_items:
            recipe_file = selected_items[0].text()
            self.log(f"選択レシピ: {recipe_file}")

    def log(self, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.txt_log.appendPlainText(f"[{timestamp}] {text}")

    # ---- コアロジック：パッチ実行エンジン ----
    def run_patch(self):
        target_root = self.txt_target.text()
        bank_root = self.txt_bank.text()
        argument = self.txt_argument.text().strip()
        
        selected_items = self.lst_recipes.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "適用するレシピ（型紙）を選択してください。")
            return
        if not target_root or not bank_root or not argument:
            QMessageBox.warning(self, "警告", "すべてのパスと引数を正しく入力してください。")
            return

        recipe_path = selected_items[0].data(Qt.UserRole)
        self.log("----------------------------------------")
        self.log(f"パッチ処理を開始します。 引数(ID): 【{argument}】")

        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_raw_str = f.read()
            
            concrete_recipe_str = recipe_raw_str.replace("$1", argument)
            recipe = json.loads(concrete_recipe_str)
            
            self.log(f"レシピ『{recipe.get('recipe_name', '未定義')}』の具現化に成功。")
            encoding = recipe.get("encoding", "shift_jis")

            meta_history = {
                "timestamp": datetime.now().isoformat(),
                "recipe_name": recipe.get("recipe_name"),
                "argument": argument,
                "backed_up_files": {}
            }

            steps = recipe.get("steps", [])
            for step in steps:
                action = step.get("action")

                if action == "copy_directory":
                    src_sub = step.get("source_relative")
                    dst_sub = step.get("destination_relative")
                    
                    full_src = os.path.join(bank_root, src_sub)
                    full_dst = os.path.join(target_root, dst_sub)
                    
                    if not os.path.exists(full_src):
                        raise FileNotFoundError(f"バンク内に指定されたソースがありません: {src_sub}")
                    
                    self.log(f"[コピー] バンクから {dst_sub} へごっそり同期中...")
                    os.makedirs(os.path.dirname(full_dst), exist_ok=True)
                    
                    if os.path.exists(full_dst):
                        shutil.rmtree(full_dst)
                    shutil.copytree(full_src, full_dst)
                    self.log(f" ➔ 完了: {dst_sub}")

                elif action == "text_replace":
                    target_relative = step.get("target_file")
                    full_target = os.path.join(target_root, target_relative)
                    
                    if not os.path.exists(full_target):
                        raise FileNotFoundError(f"ターゲットファイルが存在しません: {target_relative}")
                    
                    bak_path = full_target + ".orig"
                    if os.path.exists(bak_path):
                        self.log(f"[保護] 既に初期バックアップがあるためスキップ: {target_relative}.orig")
                    else:
                        shutil.copy2(full_target, bak_path)
                        meta_history["backed_up_files"][target_relative] = bak_path
                        self.log(f"[安全退避] 元ファイルを保存しました: {target_relative}.orig")

                    with open(full_target, "r", encoding=encoding, errors="ignore") as f:
                        file_content = f.read()

                    replacements = step.get("replacements", [])
                    replace_count = 0
                    for find_str, replace_str in replacements:
                        if find_str in file_content:
                            file_content = file_content.replace(find_str, replace_str)
                            replace_count += 1
                        else:
                            self.log(f"[注意] 置換対象の文字列が見つかりません: '{find_str}'")

                    with open(full_target, "w", encoding=encoding, newline="") as f:
                        f.write(file_content)
                    self.log(f"[テキスト置換] {target_relative} 内の {replace_count} 箇所をダイレクト更新。")

            meta_path = os.path.join(target_root, self.META_FILE_NAME)
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(meta_history, f, ensure_ascii=False, indent=2)

            self.log("➔ 【大成功】すべての連動パッチ処理が正常に完了しました！")
            QMessageBox.information(self, "完了", f"引数 {argument} に対する初期化レシピの適用に成功しました！")

        except Exception as e:
            self.log(f"❌ 【エラー発生】処理を中断しました: {str(e)}")
            QMessageBox.critical(self, "致命的エラー", f"トランザクションを中断しました:\n{str(e)}")

    def run_rollback(self):
        target_root = self.txt_target.text()
        meta_path = os.path.join(target_root, self.META_FILE_NAME)

        if not target_root or not os.path.exists(meta_path):
            QMessageBox.warning(self, "復元不可", "ターゲットルート内に過去の履歴（.patch_meta.json）が見つかりません。")
            return

        self.log("----------------------------------------")
        self.log("ロールバック処理を開始します...")

        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)

            backed_files = meta.get("backed_up_files", {})
            for rel_path, bak_path in backed_files.items():
                full_target = os.path.join(target_root, rel_path)
                if os.path.exists(bak_path):
                    shutil.copy2(bak_path, full_target)
                    os.remove(bak_path)
                    self.log(f"[復元] {rel_path} をオリジナル状態に戻しました。")

            os.remove(meta_path)
            self.log("➔ 【復元完了】フォルダ構造とファイルをパッチ前のクリーンな状態に戻しました。")
            QMessageBox.information(self, "復元完了", "パッチ適用前の状態に跡形もなく元通りに復元しました。")

        except Exception as e:
            self.log(f"❌ 復元中にエラーが発生しました: {str(e)}")
            QMessageBox.critical(self, "エラー", f"復元失敗:\n{str(e)}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TripleStagePatchManager()
    window.show()
    sys.exit(app.exec())
