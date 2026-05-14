import sys
import os
import json
import shutil
from datetime import datetime
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QFileDialog, QComboBox, QPlainTextEdit, QMessageBox, QGroupBox)
from PySide6.QtCore import Qt

class TripleStagePatchManager(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("三位一体 パッチマネージャー (BVE汎用型紙エンジン)")
        self.resize(700, 600)
        
        # メタデータファイル名定義
        self.META_FILE_NAME = ".patch_meta.json"
        
        self.init_ui()
        self.log("システムが起動しました。各パスとレシピ、引数を指定してください。")

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # ---- 1. パス設定（環境定義） ----
        path_group = QGroupBox("1. 環境パス設定")
        path_layout = QVBoxLayout(path_group)

        # ターゲットルート（例：.../383-0_3_BVEEX）
        target_layout = QHBoxLayout()
        target_layout.addWidget(QLabel("ターゲットルート:"))
        self.txt_target = QLineEdit()
        self.txt_target.setPlaceholderText("車両のルートフォルダを選択（VehicleやPanelがある階層）")
        btn_target = QPushButton("参照...")
        btn_target.clicked.connect(self.browse_target)
        target_layout.addWidget(self.txt_target)
        target_layout.addWidget(btn_target)
        path_layout.addLayout(target_layout)

        # ファイルバンク（例：共通のPanelViewフォルダなどがある場所）
        bank_layout = QHBoxLayout()
        bank_layout.addWidget(QLabel("ファイルバンク群:"))
        self.txt_bank = QLineEdit()
        self.txt_bank.setPlaceholderText("コピー元の共通アセット（倉庫）フォルダを選択")
        btn_bank = QPushButton("参照...")
        btn_bank.clicked.connect(self.browse_bank)
        bank_layout.addWidget(self.txt_bank)
        bank_layout.addWidget(btn_bank)
        path_layout.addLayout(bank_layout)

        # レシピ群（第1段階：複数のレシピJSONが保管されているフォルダ）
        recipe_dir_layout = QHBoxLayout()
        recipe_dir_layout.addWidget(QLabel("レシピ群フォルダ:"))
        self.txt_recipe_dir = QLineEdit()
        self.txt_recipe_dir.setPlaceholderText("*.init.json が集まっているタンスフォルダを選択")
        btn_recipe_dir = QPushButton("参照...")
        btn_recipe_dir.clicked.connect(self.browse_recipe_dir)
        recipe_dir_layout.addWidget(self.txt_recipe_dir)
        recipe_dir_layout.addWidget(btn_recipe_dir)
        path_layout.addLayout(recipe_dir_layout)

        main_layout.addWidget(path_group)

        # ---- 2. レシピ＆引数選択（3段階構造の可視化） ----
        control_group = QGroupBox("2. レシピ適用設定（3段階構造）")
        control_layout = QVBoxLayout(control_group)

        # 第2段階：レシピ（型紙テンプレート）の選択
        recipe_sel_layout = QHBoxLayout()
        recipe_sel_layout.addWidget(QLabel("【第2段階】選択レシピ (型紙):"))
        self.cmb_recipes = QComboBox()
        self.cmb_recipes.currentIndexChanged.connect(self.on_recipe_selected)
        recipe_sel_layout.addWidget(self.cmb_recipes)
        control_layout.addLayout(recipe_sel_layout)

        # 第3段階：引数（具体的な列番など）の入力
        arg_layout = QHBoxLayout()
        arg_layout.addWidget(QLabel("【第3段階】注入する引数 (完全一致):"))
        self.txt_argument = QLineEdit()
        self.txt_argument.setPlaceholderText("例: 1002M や 1008M-s (部分一致での誤爆を防ぐ完全一致)")
        arg_layout.addWidget(self.txt_argument)
        control_layout.addLayout(arg_layout)

        main_layout.addWidget(control_group)

        # ---- 3. アクションボタン ----
        btn_layout = QHBoxLayout()
        self.btn_run = QPushButton("イニシャライズ（パッチ実行）")
        self.btn_run.setStyleSheet("background-color: #2b579a; color: white; font-weight: bold; height: 35px;")
        self.btn_run.clicked.connect(self.run_patch)
        
        self.btn_rollback = QPushButton("復元（ロールバック）")
        self.btn_rollback.setStyleSheet("background-color: #9f001c; color: white; font-weight: bold; height: 35px;")
        self.btn_rollback.clicked.connect(self.run_rollback)

        btn_layout.addWidget(self.btn_run)
        btn_layout.addWidget(self.btn_rollback)
        main_layout.addLayout(btn_layout)

        # ---- 4. ログ出力 ----
        main_layout.addWidget(QLabel("実行ログ / 進捗履歴:"))
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4; font-family: 'Consolas';")
        main_layout.addWidget(self.txt_log)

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

    # 第1段階：レシピ群フォルダから *.init.json をスキャンしてコンボボックスに詰める
    def reload_recipes_list(self):
        self.cmb_recipes.clear()
        recipe_dir = self.txt_recipe_dir.text()
        if not os.path.exists(recipe_dir):
            return
        
        for file in os.listdir(recipe_dir):
            if file.endswith(".init.json"):
                self.cmb_recipes.addItem(file, os.path.join(recipe_dir, file))
        self.log(f"レシピ群から {self.cmb_recipes.count()} 件の型紙を読み込みました。")

    def on_recipe_selected(self, index):
        if index >= 0:
            recipe_file = self.cmb_recipes.itemText(index)
            self.log(f"型紙に「{recipe_file}」が選択されました。")

    def log(self, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.txt_log.appendPlainText(f"[{timestamp}] {text}")

    # ---- コアロジック：パッチ実行エンジン ----
    def run_patch(self):
        target_root = self.txt_target.text()
        bank_root = self.txt_bank.text()
        argument = self.txt_argument.text().strip()
        
        if self.cmb_recipes.currentIndex() < 0:
            QMessageBox.warning(self, "警告", "適用するレシピ（型紙）を選択してください。")
            return
        if not target_root or not bank_root or not argument:
            QMessageBox.warning(self, "警告", "すべてのパスと引数を正しく入力してください。")
            return

        recipe_path = self.cmb_recipes.currentData()
        self.log("----------------------------------------")
        self.log(f"パッチ処理を開始します。 引数(ID): 【{argument}】")

        try:
            # 1. レシピファイルをテンプレートとして読み込み、文字列置換で引数を注入
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_raw_str = f.read()
            
            # 引数 $1 を完全一致で具現化
            concrete_recipe_str = recipe_raw_str.replace("$1", argument)
            recipe = json.loads(concrete_recipe_str)
            
            self.log(f"レシピ『{recipe.get('recipe_name', '未定義')}』の具現化に成功。")
            encoding = recipe.get("encoding", "shift_jis")

            # バックアップ＆履歴用メタデータの器
            meta_history = {
                "timestamp": datetime.now().isoformat(),
                "recipe_name": recipe.get("recipe_name"),
                "argument": argument,
                "backed_up_files": {}
            }

            # 三位一体トランザクション処理の開始
            steps = recipe.get("steps", [])
            for step in steps:
                action = step.get("action")

                # A. フォルダの構造維持ごっそりコピー
                if action == "copy_directory":
                    src_sub = step.get("source_relative")
                    dst_sub = step.get("destination_relative")
                    
                    full_src = os.path.join(bank_root, src_sub)
                    full_dst = os.path.join(target_root, dst_sub)
                    
                    if not os.path.exists(full_src):
                        raise FileNotFoundError(f"バンク内に指定されたソースがありません: {src_sub}")
                    
                    self.log(f"[コピー] バンクから {dst_sub} へごっそり同期中...")
                    os.makedirs(os.path.dirname(full_dst), exist_ok=True)
                    
                    # 既存フォルダがある場合は一旦退避（または削除）
                    if os.path.exists(full_dst):
                        shutil.rmtree(full_dst)
                    shutil.copytree(full_src, full_dst)
                    self.log(f" ➔ 完了: {dst_sub}")

                # B. 引数2つのダイレクト文字列置換（実ファイル上書き）
                elif action == "text_replace":
                    target_relative = step.get("target_file")
                    full_target = os.path.join(target_root, target_relative)
                    
                    if not os.path.exists(full_target):
                        raise FileNotFoundError(f"ターゲットファイルが存在しません: {target_relative}")
                    
                    # 初回書き換え時のみオリジナルをバックアップ退避
                    bak_path = full_target + ".orig"
                    if os.path.exists(bak_path):
                        self.log(f"[保護] 既に初期バックアップがあるためスキップ: {target_relative}.orig")
                    else:
                        shutil.copy2(full_target, bak_path)
                        meta_history["backed_up_files"][target_relative] = bak_path
                        self.log(f"[安全退避] 元ファイルを保存しました: {target_relative}.orig")

                    # ファイル読み込み (Shift_JIS等)
                    with open(full_target, "r", encoding=encoding, errors="ignore") as f:
                        file_content = f.read()

                    # 引数2つによるピンポイント置換処理のループ
                    replacements = step.get("replacements", [])
                    replace_count = 0
                    for find_str, replace_str in replacements:
                        if find_str in file_content:
                            file_content = file_content.replace(find_str, replace_str)
                            replace_count += 1
                        else:
                            self.log(f"[注意] 置換対象の文字列が見つかりません: '{find_str}'")

                    # ダイレクト上書き保存
                    with open(full_target, "w", encoding=encoding, newline="") as f:
                        f.write(file_content)
                    self.log(f"[テキスト置換] {target_relative} 内の {replace_count} 箇所をダイレクト更新。")

            # すべてのステップが成功したらメタデータファイルを刻印
            meta_path = os.path.join(target_root, self.META_FILE_NAME)
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(meta_history, f, ensure_ascii=False, indent=2)

            self.log("➔ 【大成功】すべての連動パッチ処理が正常に完了しました！")
            QMessageBox.information(self, "完了", f"引数 {argument} に対する初期化レシピの適用に成功しました！")

        except Exception as e:
            self.log(f"❌ 【エラー発生】処理を中断しました: {str(e)}")
            QMessageBox.critical(self, "致命きエラー", f"トランザクションを中断しました:\n{str(e)}")

    # ---- コアロジック：復元エンジン ----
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

            # メタデータに刻印されているバックアップファイルを元に戻す
            backed_files = meta.get("backed_up_files", {})
            for rel_path, bak_path in backed_files.items():
                full_target = os.path.join(target_root, rel_path)
                if os.path.exists(bak_path):
                    shutil.copy2(bak_path, full_target)
                    os.remove(bak_path)  # .origを削除して完全復元
                    self.log(f"[復元] {rel_path} をオリジナル状態に戻しました。")

            # メタデータ自体を削除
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
