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
        self.txt_recipe_dir.setPlaceholderText("*.init.json が格納されているフォルダを選択...")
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
        arg_group = QGroupBox("パッチ構成（引数とアセット倉庫）")
        arg_layout = QVBoxLayout(arg_group)
        
        arg_layout.addWidget(QLabel("注入する引数（$1）:"))
        self.txt_argument = QLineEdit()
        self.txt_argument.setPlaceholderText("例: 1002M")
        self.txt_argument.setFixedHeight(45)
        self.txt_argument.setStyleSheet("font-size: 18px; font-weight: bold; color: #007bff;")
        self.txt_argument.textChanged.connect(self.resolve_target_path)
        arg_layout.addWidget(self.txt_argument)

        # ファイルバンク選択（コンパクトに配置）
        arg_layout.addSpacing(10)
        arg_layout.addWidget(QLabel("アセット倉庫（ファイルバンク）:"))
        bank_row = QHBoxLayout()
        self.txt_bank = QLineEdit()
        self.txt_bank.setPlaceholderText("共通フォルダを選択...")
        btn_bank = QPushButton("選択")
        btn_bank.setFixedWidth(80)
        btn_bank.clicked.connect(self.browse_bank)
        bank_row.addWidget(self.txt_bank)
        bank_row.addWidget(btn_bank)
        arg_layout.addLayout(bank_row)

        right_column.addWidget(arg_group)

        # ターゲットパス（内部保持用、表示はしない）
        self.txt_target = QLineEdit()
        self.txt_target.setVisible(False)

        # アクション
        action_layout = QHBoxLayout()
        self.btn_run = QPushButton("パッチを適用（イニシャライズ）")
        self.btn_run.setObjectName("btn_run")
        self.btn_run.setFixedHeight(50)
        self.btn_run.clicked.connect(self.run_patch)
        
        self.btn_rollback = QPushButton("初期状態に復元（ロールバック）")
        self.btn_rollback.setObjectName("btn_rollback")
        self.btn_rollback.setFixedHeight(50)
        self.btn_rollback.clicked.connect(self.run_rollback)

        action_layout.addWidget(self.btn_run, 2)
        action_layout.addWidget(self.btn_rollback, 1)
        right_column.addLayout(action_layout)

        # ログ
        right_column.addWidget(QLabel("実行ログ / 進捗履歴"))
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        right_column.addWidget(self.txt_log)

        main_layout.addLayout(right_column, 3)

    # ---- 共通ロジック：ファイルブラウザ ----
    def browse_bank(self):
        dir_path = QFileDialog.getExistingDirectory(self, "ファイルバンク選択")
        if dir_path: self.txt_bank.setText(os.path.normpath(dir_path))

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
            if file.endswith(".json"): # .init.json だけでなく .json 全般を対象にする
                item = QListWidgetItem(file)
                item.setData(Qt.UserRole, os.path.join(recipe_dir, file))
                self.lst_recipes.addItem(item)
        self.log(f"レシピフォルダから {self.lst_recipes.count()} 件を読み込みました。")

    def on_recipe_selected(self):
        selected_items = self.lst_recipes.selectedItems()
        if selected_items:
            recipe_file = selected_items[0].text()
            self.log(f"選択中のレシピ: {recipe_file}")
            self.resolve_target_path()

    def resolve_target_path(self):
        """レシピ内のtarget_rootを読み込み、引数$1を置換して画面に反映する"""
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
            
            # $1 を現在の引数で置換（パス自体に引数が含まれるケースに対応）
            resolved_path = target_template.replace("$1", argument)
            self.txt_target.setText(os.path.normpath(resolved_path) if resolved_path else "")
            
            # パスが決まったので履歴をリロード
            self.reload_history_list()
        except Exception as e:
            self.log(f"ターゲットパスの解析失敗: {str(e)}")
            self.txt_target.clear()

    def reload_history_list(self):
        # パスが解決されていない場合は履歴を出さない
        target_root = self.txt_target.text()
        if not target_root:
            self.lst_history.clear()
            return

        self.lst_history.clear()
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
                    display_text = f"{h_id} ({entry.get('argument')})"
                    self.lst_history.addItem(display_text)
                    match_count += 1
            
            if match_count > 0:
                self.log(f"適用先から {match_count} 件の履歴を読み込みました。")
        except Exception as e:
            self.log(f"履歴読み込みエラー: {str(e)}")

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
            QMessageBox.warning(self, "警告", "型紙（レシピ）を選択してください。")
            return
        if not target_root or not bank_root or not argument:
            QMessageBox.warning(self, "警告", "すべてのパスと引数を入力してください。")
            return

        recipe_path = selected_items[0].data(Qt.UserRole)
        history_id = f"PATCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.log("----------------------------------------")
        self.log(f"パッチ適用を開始します。ID: {history_id}")

        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_raw_str = f.read()
            
            concrete_recipe_str = recipe_raw_str.replace("$1", argument)
            recipe = json.loads(concrete_recipe_str)
            
            self.log(f"レシピ『{recipe.get('recipe_name', '未定義')}』を具現化しました。")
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
                "status": "success"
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
                        raise FileNotFoundError(f"ソースが見つかりません: {src_sub}")
                    
                    self.log(f"[同期] {dst_sub} を配置中...")
                    os.makedirs(os.path.dirname(full_dst), exist_ok=True)
                    if os.path.exists(full_dst):
                        shutil.rmtree(full_dst)
                    shutil.copytree(full_src, full_dst)

                elif action == "text_replace":
                    target_relative = step.get("target_file")
                    full_target = os.path.join(target_root, target_relative)
                    
                    if not os.path.exists(full_target):
                        raise FileNotFoundError(f"ファイルが見つかりません: {target_relative}")
                    
                    bak_path = full_target + ".orig"
                    if not os.path.exists(bak_path):
                        shutil.copy2(full_target, bak_path)
                        master_meta["initial_backups"][target_relative] = bak_path
                        self.log(f"[バックアップ] 初期状態を保存しました: {target_relative}")

                    with open(full_target, "r", encoding=encoding, errors="ignore") as f:
                        file_content = f.read()

                    replacements = step.get("replacements", [])
                    for find_str, replace_str in replacements:
                        file_content = file_content.replace(find_str, replace_str)

                    with open(full_target, "w", encoding=encoding, newline="") as f:
                        f.write(file_content)
                    self.log(f"[置換] {target_relative} を更新しました。")

            master_meta["history"][history_id] = current_entry
            master_meta["last_applied_id"] = history_id

            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(master_meta, f, ensure_ascii=False, indent=2)

            self.log("➔ パッチ適用が正常に完了しました。")
            self.reload_history_list() # 適用直後に履歴を即時更新
            QMessageBox.information(self, "完了", f"パッチを適用しました。\nID: {history_id}\n引数: {argument}")

        except Exception as e:
            self.log(f"❌ エラー: {str(e)}")
            QMessageBox.critical(self, "エラー", f"失敗しました:\n{str(e)}")

    def run_rollback(self):
        target_root = self.txt_target.text()
        meta_path = os.path.join(target_root, self.META_FILE_NAME)

        if not target_root or not os.path.exists(meta_path):
            QMessageBox.warning(self, "復元不可", "復元に必要な履歴が見つかりません。")
            return

        self.log("----------------------------------------")
        self.log("初期状態への復元を開始します...")

        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                master_meta = json.load(f)

            initial_backups = master_meta.get("initial_backups", {})
            for rel_path, bak_path in initial_backups.items():
                full_target = os.path.join(target_root, rel_path)
                if os.path.exists(bak_path):
                    shutil.copy2(bak_path, full_target)
                    os.remove(bak_path)
                    self.log(f"[復元] {rel_path} を元に戻しました。")

            os.remove(meta_path)
            self.log("➔ 初期状態への復元が完了しました。")
            self.reload_history_list()
            QMessageBox.information(self, "完了", "初期状態に復元しました。")

        except Exception as e:
            self.log(f"❌ 復元失敗: {str(e)}")
            QMessageBox.critical(self, "エラー", f"復元中にエラーが発生しました:\n{str(e)}")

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
        
        # 固有の履歴IDを生成 (タイムスタンプベース)
        history_id = f"PATCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.log("----------------------------------------")
        self.log(f"新規パッチ実行 ID: 【{history_id}】")
        self.log(f"注入引数: {argument}")

        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_raw_str = f.read()
            
            concrete_recipe_str = recipe_raw_str.replace("$1", argument)
            recipe = json.loads(concrete_recipe_str)
            
            self.log(f"レシピ『{recipe.get('recipe_name', '未定義')}』を具現化しました。")
            encoding = recipe.get("encoding", "shift_jis")

            # 既存のメタデータを読み込む（存在する場合）
            meta_path = os.path.join(target_root, self.META_FILE_NAME)
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as f:
                    master_meta = json.load(f)
            else:
                master_meta = {"history": {}, "initial_backups": {}}

            # 今回の適用内容を作成
            current_entry = {
                "timestamp": datetime.now().isoformat(),
                "recipe_name": recipe.get("recipe_name"),
                "argument": argument,
                "status": "success"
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
                        raise FileNotFoundError(f"バンク内にソースが見つかりません: {src_sub}")
                    
                    self.log(f"[同期] {dst_sub} を配置中...")
                    os.makedirs(os.path.dirname(full_dst), exist_ok=True)
                    
                    if os.path.exists(full_dst):
                        shutil.rmtree(full_dst)
                    shutil.copytree(full_src, full_dst)

                elif action == "text_replace":
                    target_relative = step.get("target_file")
                    full_target = os.path.join(target_root, target_relative)
                    
                    if not os.path.exists(full_target):
                        raise FileNotFoundError(f"ファイルが見つかりません: {target_relative}")
                    
                    # 工場出荷時状態（.orig）の永久保存
                    bak_path = full_target + ".orig"
                    if not os.path.exists(bak_path):
                        shutil.copy2(full_target, bak_path)
                        master_meta["initial_backups"][target_relative] = bak_path
                        self.log(f"[保護] 初期状態をバックアップしました: {target_relative}.orig")

                    with open(full_target, "r", encoding=encoding, errors="ignore") as f:
                        file_content = f.read()

                    replacements = step.get("replacements", [])
                    for find_str, replace_str in replacements:
                        file_content = file_content.replace(find_str, replace_str)

                    with open(full_target, "w", encoding=encoding, newline="") as f:
                        f.write(file_content)
                    self.log(f"[更新] {target_relative} を書き換えました。")

            # 履歴をマスターに登録
            master_meta["history"][history_id] = current_entry
            master_meta["last_applied_id"] = history_id

            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(master_meta, f, ensure_ascii=False, indent=2)

            self.log(f"➔ 【完了】履歴ID: {history_id} として記録されました。")
            QMessageBox.information(self, "完了", f"パッチ適用に成功しました。\nID: {history_id}\n引数: {argument}")

        except Exception as e:
            self.log(f"❌ 処理中断: {str(e)}")
            QMessageBox.critical(self, "エラー", f"実行に失敗しました:\n{str(e)}")


    def run_rollback(self):
        target_root = self.txt_target.text()
        meta_path = os.path.join(target_root, self.META_FILE_NAME)

        if not target_root or not os.path.exists(meta_path):
            QMessageBox.warning(self, "復元不可", "ターゲットルート内に過去の履歴（.patch_meta.json）が見つかりません。")
            return

        self.log("----------------------------------------")
        self.log("ロールバック（全復元）処理を開始します...")

        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                master_meta = json.load(f)

            # initial_backups に記録されたファイルを元に戻す
            initial_backups = master_meta.get("initial_backups", {})
            if not initial_backups:
                self.log("[情報] 復元対象のバックアップファイルが記録されていません。")
            
            for rel_path, bak_path in initial_backups.items():
                full_target = os.path.join(target_root, rel_path)
                if os.path.exists(bak_path):
                    shutil.copy2(bak_path, full_target)
                    os.remove(bak_path)  # .orig を削除
                    self.log(f"[復元] {rel_path} を初期状態に戻しました。")
                else:
                    self.log(f"[警告] バックアップが見つかりません: {rel_path}.orig")

            # メタデータ自体を削除（クリーンアップ）
            os.remove(meta_path)
            self.log("➔ 【復元完了】すべての変更を破棄し、初期状態に跡形もなく戻しました。")
            QMessageBox.information(self, "復元完了", "パッチ適用前のクリーンな状態に復元しました。")

        except Exception as e:
            self.log(f"❌ 復元失敗: {str(e)}")
            QMessageBox.critical(self, "エラー", f"復元中に問題が発生しました:\n{str(e)}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TripleStagePatchManager()
    window.show()
    sys.exit(app.exec())
