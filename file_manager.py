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
        
        # メタデータファイル名定義
        self.META_FILE_NAME = ".patch_meta.json"
        
        # 設定ファイルのパス (実行ファイルと同じフォルダ)
        self.SETTINGS_FILE = app_path("settings.json")
        
        self.apply_styles()
        self.init_ui()
        self.load_settings()  # 前回の設定を復元
        
        # 初期状態でレシピフォルダが未設定かつ、デフォルトのRecipeフォルダが存在する場合
        if not self.txt_recipe_dir.text() and os.path.exists(app_path("Recipe")):
            self.txt_recipe_dir.setText(app_path("Recipe"))
            self.reload_recipes_list()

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

        # レシピリスト & 履歴リスト (横並び)
        lists_layout = QHBoxLayout()
        
        recipe_vbox = QVBoxLayout()
        recipe_vbox.addWidget(QLabel("レシピ一覧:"))
        self.lst_recipes = QListWidget()
        self.lst_recipes.setStyleSheet("""
            QListWidget::item {
                padding: 4px 8px;
                font-weight: bold;
            }
            QListWidget::item:selected {
                background-color: #e7f1ff;
                color: #0056b3;
                border-left: 4px solid #007bff;
                border-radius: 4px;
            }
            QListWidget::item:hover {
                background-color: #f8f9fa;
                border-radius: 4px;
            }
        """)
        self.lst_recipes.itemSelectionChanged.connect(self.on_recipe_selected)
        recipe_vbox.addWidget(self.lst_recipes)
        lists_layout.addLayout(recipe_vbox, 1)

        history_vbox = QVBoxLayout()
        history_vbox.addWidget(QLabel("このレシピの適用履歴:"))
        self.lst_history = QListWidget()
        self.lst_history.setStyleSheet("""
            QListWidget {
                background-color: #eef2f7; /* レシピリストと明確に区別するための美しいクールグレーブルー */
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                /* カスタムQWidgetと衝突する余計な装飾をゼロ化 */
                background: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
            }
            QListWidget::item:selected {
                background-color: #e7f1ff;
                border-radius: 6px;
                border-left: 4px solid #007bff; /* 左端の美しい青アクセント線を復活 */
            }
            QListWidget::item:hover {
                background-color: #e2e8f0; /* スレート背景に完璧にマッチするホバー色 */
                border-radius: 6px;
            }
        """)
        self.lst_history.setSpacing(4)  # アイテム間に物理的で非常にクリアな隙間を作成
        history_vbox.addWidget(self.lst_history)
        lists_layout.addLayout(history_vbox, 2)
        
        recipe_nav_layout.addLayout(lists_layout)
        
        left_column.addWidget(recipe_nav_group, 1)
        
        # レシピ説明アコーディオンセクション (クリックで動的に開閉可能)
        self.desc_container = QWidget()
        desc_container_layout = QVBoxLayout(self.desc_container)
        desc_container_layout.setContentsMargins(0, 5, 0, 0)
        desc_container_layout.setSpacing(5)

        self.btn_toggle_desc = QPushButton("▶ レシピ説明を表示")
        self.btn_toggle_desc.setFixedHeight(32)
        self.btn_toggle_desc.setStyleSheet("""
            QPushButton {
                background-color: #e7f1ff;
                border: 1px solid #ced4da;
                border-radius: 6px;
                text-align: left;
                padding: 0px 12px; /* 上下パディングをゼロにして固定高32px内の文字潰れを徹底解消 */
                font-weight: bold;
                color: #0056b3;
            }
            QPushButton:hover {
                background-color: #d0e3ff;
                border-color: #a3c7ff;
            }
        """)
        self.btn_toggle_desc.clicked.connect(self.toggle_description)

        self.txt_desc = QTextEdit()
        self.txt_desc.setReadOnly(True)
        self.txt_desc.setStyleSheet("""
            QTextEdit {
                border: 1px solid #dee2e6;
                border-radius: 6px;
                background-color: #ffffff;
                padding: 6px;
                font-size: 13px;
                color: #495057;
            }
        """)
        self.txt_desc.setFixedHeight(180) # 高さを完全に固定してアコーディオン展開時の高さを保証
        self.txt_desc.setPlaceholderText("レシピを選択すると、ここに説明と予定ステップが表示されます。")
        self.txt_desc.setVisible(False) # 初期状態では非表示

        desc_container_layout.addWidget(self.btn_toggle_desc)
        desc_container_layout.addWidget(self.txt_desc)
        
        left_column.addWidget(self.desc_container, 0)
        main_layout.addLayout(left_column, 4)

        # 右カラム: 操作と実行
        right_column = QVBoxLayout()

        # 引数入力（3連レイアウト）
        arg_group = QGroupBox("パッチ構成（引数）")
        arg_layout = QVBoxLayout(arg_group)
        
        # 共通のスマートな引数スタイル
        arg_style = """
            QLineEdit {
                font-size: 15px; 
                font-weight: bold; 
                color: #007bff;
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 6px;
            }
            QLineEdit:disabled {
                background-color: #e9ecef;
                color: #6c757d;
                border: 1px solid #dee2e6;
            }
        """

        # ボタン専用のスタイリッシュなCSSスタイル
        btn_file_style = """
            QPushButton {
                background-color: #f8f9fa;
                border: 1px solid #ced4da;
                border-radius: 4px;
                color: #495057;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #e2e6ea;
                border-color: #adb5bd;
            }
            QPushButton:pressed {
                background-color: #dae0e5;
            }
            QPushButton:disabled {
                background-color: #e9ecef;
                color: #adb5bd;
                border-color: #dee2e6;
            }
        """

        # メイン引数 {M} スロット (カンマ区切り複数選択可)
        self.lbl_arg1 = QLabel("メイン引数 {M} (カンマ区切りで複数指定可)")
        self.lbl_arg1.setStyleSheet("color: #495057; font-size: 12px; font-weight: bold;")
        arg1_row = QHBoxLayout()
        self.txt_arg1 = QLineEdit()
        self.txt_arg1.setPlaceholderText("レシピを選択してください")
        self.txt_arg1.setEnabled(False)
        self.txt_arg1.setFixedHeight(38)
        self.txt_arg1.setStyleSheet(arg_style)
        self.txt_arg1.textChanged.connect(self.resolve_target_path)
        
        self.btn_file1 = QPushButton("参照...")
        self.btn_file1.setFixedWidth(75)
        self.btn_file1.setFixedHeight(38)
        self.btn_file1.setEnabled(False)
        self.btn_file1.setStyleSheet(btn_file_style)
        self.btn_file1.clicked.connect(self.browse_arg1_files)
        
        arg1_row.addWidget(self.txt_arg1)
        arg1_row.addWidget(self.btn_file1)
        
        # サブ引数 1 {S1} スロット (単一選択)
        self.lbl_arg2 = QLabel("サブ引数1 {S1} (個別指定のみ)")
        self.lbl_arg2.setStyleSheet("color: #495057; font-size: 12px; font-weight: bold;")
        arg2_row = QHBoxLayout()
        self.txt_arg2 = QLineEdit()
        self.txt_arg2.setPlaceholderText("レシピを選択してください")
        self.txt_arg2.setEnabled(False)
        self.txt_arg2.setFixedHeight(38)
        self.txt_arg2.setStyleSheet(arg_style)
        self.txt_arg2.textChanged.connect(self.resolve_target_path)
        
        self.btn_file2 = QPushButton("参照...")
        self.btn_file2.setFixedWidth(75)
        self.btn_file2.setFixedHeight(38)
        self.btn_file2.setEnabled(False)
        self.btn_file2.setStyleSheet(btn_file_style)
        self.btn_file2.clicked.connect(self.browse_arg2_file)
        
        arg2_row.addWidget(self.txt_arg2)
        arg2_row.addWidget(self.btn_file2)
        
        # サブ引数 2 {S2} スロット (単一選択)
        self.lbl_arg3 = QLabel("サブ引数2 {S2} (個別指定のみ)")
        self.lbl_arg3.setStyleSheet("color: #495057; font-size: 12px; font-weight: bold;")
        arg3_row = QHBoxLayout()
        self.txt_arg3 = QLineEdit()
        self.txt_arg3.setPlaceholderText("レシピを選択してください")
        self.txt_arg3.setEnabled(False)
        self.txt_arg3.setFixedHeight(38)
        self.txt_arg3.setStyleSheet(arg_style)
        self.txt_arg3.textChanged.connect(self.resolve_target_path)
        
        self.btn_file3 = QPushButton("参照...")
        self.btn_file3.setFixedWidth(75)
        self.btn_file3.setFixedHeight(38)
        self.btn_file3.setEnabled(False)
        self.btn_file3.setStyleSheet(btn_file_style)
        self.btn_file3.clicked.connect(self.browse_arg3_file)
        
        arg3_row.addWidget(self.txt_arg3)
        arg3_row.addWidget(self.btn_file3)

        arg_layout.addWidget(self.lbl_arg1)
        arg_layout.addLayout(arg1_row)
        arg_layout.addWidget(self.lbl_arg2)
        arg_layout.addLayout(arg2_row)
        arg_layout.addWidget(self.lbl_arg3)
        arg_layout.addLayout(arg3_row)
        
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

        # 実行ログ (QGroupBoxを用いて美しい青タイトルと角丸枠へ統合)
        log_group = QGroupBox("実行ログ / 進捗履歴")
        log_layout = QVBoxLayout(log_group)
        log_layout.setContentsMargins(12, 16, 12, 12)
        
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setStyleSheet("QPlainTextEdit { border: none; background-color: #ffffff; }")
        log_layout.addWidget(self.txt_log)
        
        right_column.addWidget(log_group)

        main_layout.addLayout(right_column, 3)

    # ---- 設定の保存・読み込み ----
    def load_settings(self):
        """settings.jsonからレシピフォルダパスを読み込み、UIに反映する"""
        if os.path.exists(self.SETTINGS_FILE):
            try:
                with open(self.SETTINGS_FILE, "r", encoding="utf-8") as f:
                    settings = json.load(f)
                recipe_dir = settings.get("recipe_dir", "")
                if recipe_dir and os.path.exists(recipe_dir):
                    self.txt_recipe_dir.setText(recipe_dir)
                    self.reload_recipes_list()
                    self.log(f"前回のレシピフォルダを復元: {recipe_dir}")
            except Exception as e:
                self.log(f"設定読み込みエラー: {str(e)}")

    def save_settings(self):
        """現在のレシピフォルダパスをsettings.jsonに保存する"""
        try:
            settings = {"recipe_dir": self.txt_recipe_dir.text()}
            with open(self.SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
        except Exception as e:
            self.log(f"設定保存エラー: {str(e)}")

    # ---- 共通ロジック：ファイルブラウザ ----
    def get_desktop_path(self):
        """安全にデスクトップフォルダのパスを取得する"""
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        if not os.path.exists(desktop):
            desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
        if not os.path.exists(desktop):
            desktop = os.path.expanduser("~")
        return os.path.normpath(desktop)

    def get_resolve_start_dir(self, target_arg_index):
        """現在の選択中レシピの target_root に基づいて、初期表示する実在フォルダを特定する。
        実在しない場合はデスクトップパスを返す。
        """
        fallback_dir = self.get_desktop_path()
        
        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes:
            return fallback_dir
            
        recipe_path = selected_recipes[0].data(Qt.UserRole)
        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_data = json.load(f)
            target_template = recipe_data.get("target_root", "")
            if not target_template:
                return fallback_dir
                
            # 各引数の入力値取得。現在参照ボタンを押した引数は空文字列としてプレビュー
            val1 = self.txt_arg1.text().strip() if target_arg_index != 1 else ""
            val2 = self.txt_arg2.text().strip() if target_arg_index != 2 else ""
            val3 = self.txt_arg3.text().strip() if target_arg_index != 3 else ""
            
            # 引数1がカンマ区切りの場合は最初の1つ目をプレビューに使う
            val1_list = [v.strip() for v in val1.split(",") if v.strip()]
            preview_val1 = val1_list[0] if val1_list else ""
            
            resolved = self.replace_placeholders(target_template, [preview_val1, val2, val3])
            if not resolved:
                return fallback_dir
                
            normalized = os.path.normpath(resolved)
            
            # ガード：空、カレント、プレースホルダーが残っている場合は即フォールバック
            if normalized in ("", ".", "None") or any(p in normalized for p in ['{M}', '{S1}', '{S2}']):
                return fallback_dir
                
            # 実在するフォルダならそれを返す
            if os.path.exists(normalized) and os.path.isdir(normalized):
                return normalized
                
            # 1階層ずつ遡って実在するフォルダを探す
            parts = normalized.split(os.sep)
            while parts:
                current_path = os.sep.join(parts)
                if current_path and current_path not in ("", ".", "None") and not any(p in current_path for p in ['{M}', '{S1}', '{S2}']):
                    if os.path.exists(current_path) and os.path.isdir(current_path):
                        return current_path
                parts.pop()
                
            return fallback_dir
        except Exception as e:
            self.log(f"初期フォルダ解決エラー: {str(e)}")
            return fallback_dir

    def browse_recipe_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "レシピ保存先フォルダ選択")
        if dir_path:
            self.txt_recipe_dir.setText(os.path.normpath(dir_path))
            self.save_settings()  # フォルダ選択時に自動保存
            self.reload_recipes_list()

    def browse_arg1_files(self):
        """引数1用に対象を選択（ファイルかフォルダかを問い、複数選択可）"""
        from custom_dialog import FileOrFolderDialog
        
        # 1. ファイルかフォルダかを選択させる
        choice = QMessageBox.file_or_folder(self, "対象選択", "選択する対象の種類を選んでください。\n（複数選択が可能です）")
        
        if choice == -1: # キャンセル
            return
            
        start_dir = self.get_resolve_start_dir(1)
        selected_paths = []

        if choice == FileOrFolderDialog.FILE:
            # ファイル複数選択
            files, _ = QFileDialog.getOpenFileNames(self, "ファイル選択（複数選択可）", start_dir)
            if files:
                selected_paths = files
        
        elif choice == FileOrFolderDialog.FOLDER:
            # フォルダ複数選択 (QFileDialogをカスタマイズして実現)
            dialog = QFileDialog(self)
            dialog.setWindowTitle("フォルダ選択（複数選択可）")
            dialog.setDirectory(start_dir)
            dialog.setFileMode(QFileDialog.Directory)
            dialog.setOption(QFileDialog.ShowDirsOnly, True)
            dialog.setOption(QFileDialog.DontUseNativeDialog, True) # 複数フォルダ選択には非ネイティブが必要
            
            # 複数選択を有効にするためのハック
            list_view = dialog.findChild(QListView, "listView")
            if list_view:
                list_view.setSelectionMode(QAbstractItemView.ExtendedSelection)
            tree_view = dialog.findChild(QTreeView)
            if tree_view:
                tree_view.setSelectionMode(QAbstractItemView.ExtendedSelection)
                
            if dialog.exec():
                selected_paths = dialog.selectedFiles()

        if selected_paths:
            normalized_paths = [os.path.normpath(p) for p in selected_paths]
            # 既存の入力がある場合はカンマで連結、なければ上書き
            self.txt_arg1.setText(",".join(normalized_paths))

    def browse_arg2_file(self):
        """引数2用に対象を選択（ファイルかフォルダかを問う、単一選択）"""
        from custom_dialog import FileOrFolderDialog
        choice = QMessageBox.file_or_folder(self, "対象選択", "選択する対象の種類を選んでください。")
        
        if choice == -1: return
        
        start_dir = self.get_resolve_start_dir(2)
        if choice == FileOrFolderDialog.FILE:
            file_path, _ = QFileDialog.getOpenFileName(self, "引数 2 用のファイル選択", start_dir)
            if file_path:
                self.txt_arg2.setText(os.path.normpath(file_path))
        elif choice == FileOrFolderDialog.FOLDER:
            dir_path = QFileDialog.getExistingDirectory(self, "引数 2 用のフォルダ選択", start_dir)
            if dir_path:
                self.txt_arg2.setText(os.path.normpath(dir_path))

    def browse_arg3_file(self):
        """引数3用に対象を選択（ファイルかフォルダかを問う、単一選択）"""
        from custom_dialog import FileOrFolderDialog
        choice = QMessageBox.file_or_folder(self, "対象選択", "選択する対象の種類を選んでください。")
        
        if choice == -1: return
        
        start_dir = self.get_resolve_start_dir(3)
        if choice == FileOrFolderDialog.FILE:
            file_path, _ = QFileDialog.getOpenFileName(self, "引数 3 用のファイル選択", start_dir)
            if file_path:
                self.txt_arg3.setText(os.path.normpath(file_path))
        elif choice == FileOrFolderDialog.FOLDER:
            dir_path = QFileDialog.getExistingDirectory(self, "引数 3 用のフォルダ選択", start_dir)
            if dir_path:
                self.txt_arg3.setText(os.path.normpath(dir_path))

    def reload_recipes_list(self):
        self.lst_recipes.clear()
        self.lst_history.clear()
        self.txt_target.clear()
        recipe_dir = self.txt_recipe_dir.text()
        if not os.path.exists(recipe_dir):
            return
        
        for file in os.listdir(recipe_dir):
            if file.endswith(".json"):
                full_path = os.path.join(recipe_dir, file)
                # フォールバックとして拡張子を除いたファイル名を用意
                display_name = os.path.splitext(file)[0]
                try:
                    with open(full_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        recipe_name = data.get("recipe_name")
                        if recipe_name:
                            display_name = recipe_name
                except Exception as e:
                    self.log(f"レシピ読み込み失敗 ({file}): {str(e)}")
                
                item = QListWidgetItem(display_name)
                item.setData(Qt.UserRole, full_path)
                self.lst_recipes.addItem(item)
        self.log(f"レシピを {self.lst_recipes.count()} 件読み込みました。")

    def on_recipe_selected(self):
        selected_items = self.lst_recipes.selectedItems()
        if selected_items:
            recipe_file = selected_items[0].text()
            self.log(f"選択中のレシピ: {recipe_file}")
            
            # レシピ選択時のみ、説明欄を更新する
            recipe_path = selected_items[0].data(Qt.UserRole)
            try:
                with open(recipe_path, "r", encoding="utf-8") as f:
                    recipe_data = json.load(f)
                self.print_recipe_summary(recipe_data)
            except Exception as e:
                self.log(f"レシピ読み込みエラー: {str(e)}")

            self.resolve_target_path()

    def resolve_target_path(self):
        """レシピ内のtarget_rootを読み込み、引数を置換して画面に反映する"""
        selected_recipes = self.lst_recipes.selectedItems()
        if not selected_recipes:
            self.txt_target.clear()
            self.txt_desc.clear() # レシピ説明欄も美しくクリア
            for txt_arg in [self.txt_arg1, self.txt_arg2, self.txt_arg3]:
                txt_arg.clear()
                txt_arg.setEnabled(False)
                txt_arg.setPlaceholderText("レシピを選択してください")
            for btn_file in [self.btn_file1, self.btn_file2, self.btn_file3]:
                btn_file.setEnabled(False)
            return

        recipe_path = selected_recipes[0].data(Qt.UserRole)

        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_raw_str = f.read()
            
            # 新形式プレースホルダー {M}, {S1}, {S2} のみ自動検知
            has_m = "{M}" in recipe_raw_str
            has_s1 = "{S1}" in recipe_raw_str
            has_s2 = "{S2}" in recipe_raw_str
            
            # 1. メイン引数 {M} のアクティブ制御
            if has_m:
                self.txt_arg1.setEnabled(True)
                self.btn_file1.setEnabled(True)
                self.txt_arg1.setPlaceholderText("メイン引数{M}を入力 (カンマ区切りで複数指定可)")
            else:
                self.txt_arg1.clear()
                self.txt_arg1.setEnabled(False)
                self.btn_file1.setEnabled(False)
                self.txt_arg1.setPlaceholderText("不要")

            # 2. サブ引数 1 {S1} のアクティブ制御
            if has_s1:
                self.txt_arg2.setEnabled(True)
                self.btn_file2.setEnabled(True)
                self.txt_arg2.setPlaceholderText("サブ引数1{S1}を入力 (単一値のみ)")
            else:
                self.txt_arg2.clear()
                self.txt_arg2.setEnabled(False)
                self.btn_file2.setEnabled(False)
                self.txt_arg2.setPlaceholderText("不要")

            # 3. サブ引数 2 {S2} のアクティブ制御
            if has_s2:
                self.txt_arg3.setEnabled(True)
                self.btn_file3.setEnabled(True)
                self.txt_arg3.setPlaceholderText("サブ引数2{S2}を入力 (単一値のみ)")
            else:
                self.txt_arg3.clear()
                self.txt_arg3.setEnabled(False)
                self.btn_file3.setEnabled(False)
                self.txt_arg3.setPlaceholderText("不要")

            recipe_data = json.loads(recipe_raw_str)
            target_template = recipe_data.get("target_root", "")
            
            # プレビュー表示用: 引数1がカンマ区切りの場合は「最初の1つ目」を抜き取ってパスプレビューを解決
            val1_full = self.txt_arg1.text().strip()
            val1_list = [v.strip() for v in val1_full.split(",") if v.strip()]
            preview_val1 = val1_list[0] if val1_list else ""
            
            val2 = self.txt_arg2.text().strip()
            val3 = self.txt_arg3.text().strip()
            
            preview_args = [preview_val1, val2, val3]
            resolved_path = self.replace_placeholders(target_template, preview_args)
            self.txt_target.setText(os.path.normpath(resolved_path) if resolved_path else "")
            self.reload_history_list()
        except Exception as e:
            self.log(f"ターゲットパス解析エラー: {str(e)}")
            self.txt_target.clear()

    def print_recipe_summary(self, recipe_data):
        """レシピの処理手順と概要を『レシピ説明欄』に流し込む"""

        def highlight_args(text):
            """プレースホルダーをHTMLで青文字・太字に変換"""
            text = text.replace("{M}", '<b style="color: #007bff;">{M}</b>')
            text = text.replace("{S1}", '<b style="color: #007bff;">{S1}</b>')
            text = text.replace("{S2}", '<b style="color: #007bff;">{S2}</b>')
            return text

        summary_lines = []
        
        # 1. 新規 "description" セクションの抽出と追加
        desc = recipe_data.get("description")
        if desc:
            summary_lines.append("<b>【レシピ概要】</b>")
            summary_lines.append(str(desc))
            summary_lines.append("")  # 空行で区切る
        
        # 2. ターゲットルートの表示 (引数を強調)
        target_root = recipe_data.get("target_root", "")
        if target_root:
            summary_lines.append("<b>【適用先】</b>")
            summary_lines.append(f" {highlight_args(target_root)}")
            summary_lines.append("")  # 空行で区切る
            
        summary_lines.append("<b>【予定されている処理ステップ】</b>")
        steps = recipe_data.get("steps", [])
        if not steps:
            summary_lines.append("・ 処理ステップは定義されていません。")
        else:
            for i, step in enumerate(steps, 1):
                action = step.get("action")
                # アクション名を強調（太字 + 青色）
                def format_action(name):
                    return f'<b style="color: #0056b3;">[{name}]</b>'

                if action == "copy_directory":
                    src = step.get("source") or step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {i}. {format_action('フォルダ同期')} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "copy_file":
                    src = step.get("source") or step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {i}. {format_action('ファイルコピー')} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "delete":
                    target = step.get("target_relative", "")
                    summary_lines.append(f" {i}. {format_action('削除')} {highlight_args(target)}")
                elif action == "rename":
                    src = step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {i}. {format_action('名前変更')} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "move":
                    src = step.get("source_relative", "")
                    dst = step.get("destination_relative", "")
                    summary_lines.append(f" {i}. {format_action('切り取り')} {highlight_args(src)} ➔ {highlight_args(dst)}")
                elif action == "text_replace":
                    target = step.get("target_file", "")
                    summary_lines.append(f" {i}. {format_action('文字列置換')} {highlight_args(target)}")
                    replacements = step.get("replacements", [])
                    for find_str, replace_str in replacements:
                        find_disp = find_str.replace("\n", "\\n")
                        replace_disp = replace_str.replace("\n", "\\n")
                        summary_lines.append(f"     └ \"{highlight_args(find_disp)}\" ➔ \"{highlight_args(replace_disp)}\"")
                elif action == "text_append":
                    target = step.get("target_file", "")
                    text = step.get("text", "").replace("\n", "\\n")
                    summary_lines.append(f" {i}. {format_action('テキスト追記')} {highlight_args(target)}: \"{text}\"")
                else:
                    summary_lines.append(f" {i}. {format_action('不明処理')} {action}")

        # レシピ説明欄にHTMLとして流し込む
        desc_text = "<br>".join(summary_lines)
        self.txt_desc.setHtml(desc_text)

    def toggle_description(self):
        """レシピ説明欄の表示・非表示を動的に切り替える（アコーディオン挙動）"""
        if self.txt_desc.isVisible():
            self.txt_desc.setVisible(False)
            self.btn_toggle_desc.setText("▶ レシピ説明を表示")
        else:
            self.txt_desc.setVisible(True)
            self.btn_toggle_desc.setText("▼ レシピ説明を折りたたむ")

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
        except Exception as e:
            self.log(f"レシピ読み込み失敗 ({os.path.basename(recipe_path)}): {str(e)}")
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
                    arg_val = entry.get('argument')
                    arg_text = str(arg_val) if arg_val is not None else '引数なし'
                    
                    # 長いパスが含まれる場合はファイル名のみに簡略化する
                    display_arg = '引数なし'
                    if arg_text and arg_text != '引数なし':
                        parts = arg_text.split(',')
                        display_parts = []
                        for part in parts:
                            part = part.strip()
                            if part:
                                base = os.path.basename(part)
                                if not base: # 末尾がスラッシュの場合の対策
                                    base = os.path.basename(os.path.dirname(part))
                                display_parts.append(base if base else part)
                            else:
                                display_parts.append(part)
                        display_arg = ", ".join(display_parts)
                    else:
                        display_arg = arg_text
                    
                    # 各アイテム専用 of カスタムQWidgetコンテナを作成
                    widget = QWidget()
                    widget.setObjectName("HistoryItemWidget")
                    widget.setStyleSheet("""
                        QWidget#HistoryItemWidget {
                            border-bottom: 1px solid #cbd5e1; /* レコード間の美しい境界線 */
                            background: transparent;
                        }
                    """)
                    widget.setFixedHeight(52)  # 文字が絶対に潰れないように高さをゆったりと固定化
                    
                    layout = QVBoxLayout(widget)
                    layout.setContentsMargins(12, 5, 10, 5)
                    layout.setSpacing(3)
                    
                    # 1行目: メイン引数のみをダイレクトに大きめ・太字で表示
                    lbl_top = QLabel(str(display_arg))
                    lbl_top.setStyleSheet("font-size: 13px; font-weight: bold; color: #212529; background: transparent;")
                    
                    # 2行目: パッチIDを小さめ・薄め（グレー）で表示（記号なしの生ID）
                    lbl_bottom = QLabel(str(h_id))
                    lbl_bottom.setStyleSheet("font-size: 10px; color: #868e96; background: transparent; padding-left: 2px;")
                    
                    layout.addWidget(lbl_top)
                    layout.addWidget(lbl_bottom)
                    
                    item = QListWidgetItem()
                    item.setData(Qt.UserRole, h_id) # 内部データとしてIDを保持
                    item.setSizeHint(QSize(200, 52)) # 明示的なサイズヒントで完全保証
                    
                    self.lst_history.addItem(item)
                    self.lst_history.setItemWidget(item, widget)
                    match_count += 1
            # ログ出力なし（引数入力のたびに更新されるため）
        except Exception as e:
            self.log(f"履歴読み込みエラー ({os.path.basename(meta_path)}): {str(e)}")

    def log(self, text):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.txt_log.appendPlainText(f"[{timestamp}] {text}")

    def replace_placeholders(self, template_str, argument_data):
        """{M}, {S1}, {S2} の新形式プレースホルダーのみを置換する (文字列およびリストに両対応)"""
        if isinstance(argument_data, (list, tuple)):
            args = argument_data
        else:
            args = argument_data.split() if argument_data else []
            
        result = template_str
        # 最低3つのスロットを確保してインデックス境界安全を保証
        padded_args = list(args) + [""] * (3 - len(args))
        
        m1_val = str(padded_args[0]) if padded_args[0] is not None else ""
        s1_val = str(padded_args[1]) if padded_args[1] is not None else ""
        s2_val = str(padded_args[2]) if padded_args[2] is not None else ""
        
        # 新形式 {M}, {S1}, {S2} のみの置換
        result = result.replace("{M}", m1_val)
        result = result.replace("{S1}", s1_val)
        result = result.replace("{S2}", s2_val)
        
        return result

    # ---- コアロジック：パッチ実行・復元エンジン ----
    def run_patch(self):
        selected_items = self.lst_recipes.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "警告", "レシピを選択してください。")
            return

        recipe_path = selected_items[0].data(Qt.UserRole)
        
        try:
            with open(recipe_path, "r", encoding="utf-8") as f:
                recipe_raw_str = f.read()
            
            # レシピデータを仮パースして target_root のテンプレート文字列やプレースホルダー有無を取得
            temp_recipe = json.loads(recipe_raw_str)
            target_root_template = temp_recipe.get("target_root", "")
            
            has_m = "{M}" in recipe_raw_str
            has_s1 = "{S1}" in recipe_raw_str
            has_s2 = "{S2}" in recipe_raw_str
            
            # 各引数の入力値取得
            val1_full = self.txt_arg1.text().strip()
            val2 = self.txt_arg2.text().strip()
            val3 = self.txt_arg3.text().strip()
            
            # メイン引数1のみカンマで分割して実行リストを作成
            val1_list = [v.strip() for v in val1_full.split(",") if v.strip()]
            if not val1_list:
                val1_list = [""] # 未入力の場合は空文字1件として扱う

            # バリデーションチェック
            if has_m and not val1_list[0]:
                QMessageBox.warning(self, "警告", "メイン引数 {M} の入力が必要です。")
                return
            if has_s1 and not val2:
                QMessageBox.warning(self, "警告", "サブ引数 1 {S1} の入力が必要です。")
                return
            if has_s2 and not val3:
                QMessageBox.warning(self, "警告", "サブ引数 2 {S2} の入力が必要です。")
                return

            self.log("----------------------------------------")
            self.log(f"一括パッチ適用処理を開始します (全 {len(val1_list)} 件)...")

            success_count = 0
            failures = []

            for concrete_val1 in val1_list:
                current_args = [concrete_val1, val2, val3]
                display_args_str = ", ".join(filter(None, current_args))
                
                # ターゲットごとのパス置換解決
                resolved_target_root = self.replace_placeholders(target_root_template, current_args)
                resolved_target_root = os.path.normpath(resolved_target_root)
                
                if not resolved_target_root or resolved_target_root == ".":
                    self.log(f"❌ エラー [{concrete_val1}]: ターゲットフォルダのパス解決に失敗しました。")
                    failures.append((concrete_val1 or "単一適用", "ターゲットフォルダのパス解決失敗"))
                    continue

                # JSONエスケープ処理を施した引数リストを作成（JSONデコードエラー対策）
                json_safe_args = []
                for val in current_args:
                    if val is not None:
                        # json.dumpsでエスケープし、前後のダブルクォーテーションをカットする
                        safe_val = json.dumps(val, ensure_ascii=False)[1:-1]
                        json_safe_args.append(safe_val)
                    else:
                        json_safe_args.append("")

                # レシピ文字列自体の置換解決とJSONロード
                concrete_recipe_str = self.replace_placeholders(recipe_raw_str, json_safe_args)
                recipe = json.loads(concrete_recipe_str)
                encoding = recipe.get("encoding", "shift_jis")

                self.log(f"➢ [{concrete_val1 or '個別適用'}] 適用先: {resolved_target_root}")
                affected_files = []

                try:
                    # 個別ターゲットフォルダの履歴メタデータ読み込み
                    meta_path = os.path.join(resolved_target_root, self.META_FILE_NAME)
                    if os.path.exists(meta_path):
                        with open(meta_path, "r", encoding="utf-8") as f:
                            master_meta = json.load(f)
                    else:
                        master_meta = {"history": {}, "initial_backups": {}}

                    # 衝突しないユニークなパッチID生成 (引数なし、秒数末尾に_00, _01とインクリメント)
                    base_id = f"PATCH_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    seq = 0
                    while True:
                        history_id = f"{base_id}_{seq:02d}"
                        if history_id not in master_meta.get("history", {}):
                            break
                        seq += 1

                    current_entry = {
                        "timestamp": datetime.now().isoformat(),
                        "recipe_name": recipe.get("recipe_name"),
                        "argument": display_args_str,
                        "status": "success",
                        "affected_files": []
                    }

                    # 各処理ステップを安全に実行
                    for step in recipe.get("steps", []):
                        action = step.get("action")
                        
                        if action == "copy_directory":
                            rel_dst = step.get("destination_relative")
                            src = step.get("source") or step.get("source_relative")
                            dst = os.path.join(resolved_target_root, rel_dst)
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
                            self.log(f"  [同期] {rel_dst} 完了")

                        elif action == "copy_file":
                            rel_dst = step.get("destination_relative")
                            src = step.get("source") or step.get("source_relative")
                            dst = os.path.join(resolved_target_root, rel_dst)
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
                            self.log(f"  [コピー] {rel_dst} 完了")

                        elif action == "delete":
                            rel_target = step.get("target_relative")
                            full_target = os.path.join(resolved_target_root, rel_target)
                            if not os.path.exists(full_target):
                                self.log(f"  [スキップ] 削除対象不在: {rel_target}")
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
                            self.log(f"  [削除] {rel_target} 完了")

                        elif action == "rename":
                            rel_src = step.get("source_relative")
                            rel_dst = step.get("destination_relative")
                            full_src = os.path.join(resolved_target_root, rel_src)
                            full_dst = os.path.join(resolved_target_root, rel_dst)
                            if not os.path.exists(full_src): raise FileNotFoundError(f"対象不在: {rel_src}")
                            
                            # 1. 変更前のバックアップ（復元時に元の名前に戻せるようにする）
                            bak_suffix_src = ".orig_dir" if os.path.isdir(full_src) else ".orig"
                            bak_path_src = full_src + bak_suffix_src
                            if not os.path.exists(bak_path_src):
                                if os.path.isdir(full_src): shutil.copytree(full_src, bak_path_src)
                                else: shutil.copy2(full_src, bak_path_src)
                                master_meta["initial_backups"][rel_src] = bak_path_src
                            
                            # 2. 変更先が既に存在する場合のバックアップ（上書き退避）
                            should_backup = step.get("backup", True)
                            if should_backup and os.path.exists(full_dst):
                                bak_suffix_dst = ".orig_dir" if os.path.isdir(full_dst) else ".orig"
                                bak_path_dst = full_dst + bak_suffix_dst
                                if not os.path.exists(bak_path_dst):
                                    if os.path.isdir(full_dst): shutil.copytree(full_dst, bak_path_dst)
                                    else: shutil.copy2(full_dst, bak_path_dst)
                                    master_meta["initial_backups"][rel_dst] = bak_path_dst
                            
                            os.makedirs(os.path.dirname(full_dst), exist_ok=True)
                            if os.path.exists(full_dst):
                                if os.path.isdir(full_dst): shutil.rmtree(full_dst)
                                else: os.remove(full_dst)
                                
                            os.rename(full_src, full_dst)
                            affected_files.append(rel_src)
                            affected_files.append(rel_dst)
                            self.log(f"  [改名] {rel_src} -> {rel_dst}")

                        elif action == "move":
                            rel_src = step.get("source_relative")
                            rel_dst = step.get("destination_relative")
                            full_src = os.path.join(resolved_target_root, rel_src)
                            full_dst = os.path.join(resolved_target_root, rel_dst)
                            if not os.path.exists(full_src): raise FileNotFoundError(f"移動元不在: {rel_src}")
                            
                            # 1. 移動元のバックアップ（復元時に元の位置に戻せるようにする）
                            bak_suffix_src = ".orig_dir" if os.path.isdir(full_src) else ".orig"
                            bak_path_src = full_src + bak_suffix_src
                            if not os.path.exists(bak_path_src):
                                if os.path.isdir(full_src): shutil.copytree(full_src, bak_path_src)
                                else: shutil.copy2(full_src, bak_path_src)
                                master_meta["initial_backups"][rel_src] = bak_path_src
                            
                            # 2. 移動先が既に存在する場合のバックアップ（上書き退避）
                            should_backup = step.get("backup", True)
                            if should_backup and os.path.exists(full_dst):
                                bak_suffix_dst = ".orig_dir" if os.path.isdir(full_dst) else ".orig"
                                bak_path_dst = full_dst + bak_suffix_dst
                                if not os.path.exists(bak_path_dst):
                                    if os.path.isdir(full_dst): shutil.copytree(full_dst, bak_path_dst)
                                    else: shutil.copy2(full_dst, bak_path_dst)
                                    master_meta["initial_backups"][rel_dst] = bak_path_dst
                            
                            os.makedirs(os.path.dirname(full_dst), exist_ok=True)
                            if os.path.exists(full_dst):
                                if os.path.isdir(full_dst): shutil.rmtree(full_dst)
                                else: os.remove(full_dst)
                                
                            shutil.move(full_src, full_dst)
                            affected_files.append(rel_src)
                            affected_files.append(rel_dst)
                            self.log(f"  [移動] {rel_src} ➔ {rel_dst} 完了")

                        elif action == "text_replace":
                            rel_target = step.get("target_file")
                            full_target = os.path.join(resolved_target_root, rel_target)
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
                            self.log(f"  [置換] {rel_target} 完了")

                        elif action == "text_append":
                            rel_target = step.get("target_file")
                            text = step.get("text", "")
                            full_target = os.path.join(resolved_target_root, rel_target)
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
                            self.log(f"  [追記] {rel_target} 完了")

                    current_entry["affected_files"] = affected_files
                    master_meta["history"][history_id] = current_entry
                    
                    # メタデータを保存
                    os.makedirs(resolved_target_root, exist_ok=True)
                    with open(meta_path, "w", encoding="utf-8") as f:
                        json.dump(master_meta, f, ensure_ascii=False, indent=2)

                    self.log(f"➔ [{concrete_val1 or '個別適用'}] パッチ適用完了。")
                    success_count += 1
                except Exception as e_inner:
                    self.log(f"❌ エラー [{concrete_val1 or '個別適用'}]: {str(e_inner)}")
                    failures.append((concrete_val1 or "個別適用", str(e_inner)))

            # 全ループ終了後の処理
            # (自動クリアすると履歴一覧が消えてしまうため、クリア処理は行いません)
            # for txt_arg in [self.txt_arg1, self.txt_arg2, self.txt_arg3]:
            #     txt_arg.clear()

            self.reload_history_list()
            QApplication.processEvents()

            if failures:
                fail_msgs = "\n".join([f"・{val}: {err}" for val, err in failures])
                QMessageBox.warning(self, "適用完了 (一部失敗あり)", 
                                    f"一括パッチ適用処理が完了しました。\n\n成功件数: {success_count}件\n失敗件数: {len(failures)}件\n\n失敗した詳細情報:\n{fail_msgs}")
            else:
                QMessageBox.information(self, "完了", f"すべてのターゲットへのパッチ適用が正常に完了しました！\n総適用数: {success_count}件")

        except Exception as e:
            self.log(f"❌ システムエラー: {str(e)}")
            QMessageBox.critical(self, "エラー", f"予期せぬ重大なエラーが発生しました:\n{str(e)}")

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
            
            # 履歴が完全にゼロになった場合は、不要になった管理メタファイルをディスクから美しく自動消去
            if not master_meta.get("history"):
                if os.path.exists(meta_path):
                    os.remove(meta_path)
                self.log(f"➔ 履歴がすべて復元されたため、管理用メタファイル {self.META_FILE_NAME} を自動消去しました。")
            else:
                # 履歴が残っている場合のみ上書き保存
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
