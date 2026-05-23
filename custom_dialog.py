# -*- coding: utf-8 -*-
"""
PySide6用の完全無音・極上モダンライトモード独自ダイアログシステム。
標準のQMessageBoxで発生するWindowsのOSシステムビープ音を100%カットし、
アンチエイリアスの効いた美しい角丸透過ウィンドウを表示します。
他プロジェクトへの流用が容易なスタンドアロン仕様です。
"""

import sys
from PySide6.QtWidgets import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, 
                             QLabel, QPushButton, QFrame, QWidget, QGraphicsOpacityEffect,
                             QGraphicsDropShadowEffect)
from PySide6.QtCore import Qt, QSize, QPropertyAnimation, QEasingCurve, QPoint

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
        self.setWindowOpacity(0) # 初期状態を透明に
        
        # --- (配色ロジックは変更なし) ---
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

        # 外側レイアウト（影を表示するために余白を確保）
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(15, 15, 15, 15)

        # メインコンテナウィジェット
        self.container = QWidget()
        self.container.setObjectName("container")

        # ドロップシャドウ効果の追加
        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(20)
        self.shadow.setColor(Qt.black)
        self.shadow.setXOffset(0)
        self.shadow.setYOffset(4)
        from PySide6.QtGui import QColor
        self.shadow.setColor(QColor(0, 0, 0, 80)) # 薄い影
        self.container.setGraphicsEffect(self.shadow)
        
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
        
        # フレームレス用ヘッダータイトル（上部左側に美しく配置）
        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet(f"font-size: 13px; color: {title_color}; font-weight: bold; text-transform: uppercase; border: none;")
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
        
    def showEvent(self, event):
        """表示時にフェードインとスライドのアニメーションを実行"""
        super().showEvent(event)
        
        # 1. フェードインアニメーション（ウィンドウ全体の不透明度を操作）
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_anim.setDuration(350)
        self.fade_anim.setStartValue(0)
        self.fade_anim.setEndValue(1)
        self.fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        
        # 2. スライドアップアニメーション
        self.pos_anim = QPropertyAnimation(self, b"pos")
        self.pos_anim.setDuration(400)
        curr_pos = self.pos()
        self.pos_anim.setStartValue(QPoint(curr_pos.x(), curr_pos.y() + 15))
        self.pos_anim.setEndValue(curr_pos)
        self.pos_anim.setEasingCurve(QEasingCurve.OutCubic)
        
        self.fade_anim.start()
        self.pos_anim.start()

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

    @staticmethod
    def file_or_folder(parent, title, message):
        """ファイルかフォルダかを選択させる"""
        dlg = FileOrFolderDialog(parent, title, message)
        return dlg.exec()

    # QMessageBoxとの互換性のためのフラグ
    Yes = 16384
    No = 65536

class FileOrFolderDialog(QDialog):
    """ファイルかフォルダかを選択させるための専用ダイアログ"""
    FILE = 10
    FOLDER = 20

    def __init__(self, parent, title, message):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setWindowOpacity(0) # 初期状態を透明に
        
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(15, 15, 15, 15)
        
        self.container = QFrame()
        self.container.setObjectName("container")

        # ドロップシャドウ効果の追加
        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(20)
        from PySide6.QtGui import QColor
        self.shadow.setColor(QColor(0, 0, 0, 80)) # 薄い影
        self.shadow.setXOffset(0)
        self.shadow.setYOffset(4)
        self.container.setGraphicsEffect(self.shadow)
        self.container.setStyleSheet("""
            #container {
                background-color: #f4f9ff;
                border: 2px solid #b6d4fe;
                border-radius: 12px;
            }
            QLabel { color: #082a5c; font-family: 'Segoe UI', 'Meiryo'; font-size: 14px; border: none; font-weight: bold; }
            QPushButton {
                background-color: #e7f1ff;
                color: #004085;
                border: 1px solid #b6d4fe;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 13px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover { background-color: #cfe2ff; border-color: #888888; }
            QPushButton:pressed { background-color: #bacbe6; }
            #btn_cancel { background-color: #f8f9fa; border: 1px solid #ced4da; color: #495057; }
            #btn_cancel:hover { background-color: #e2e6ea; }
        """)
        
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(25, 20, 25, 25)
        layout.setSpacing(15)
        
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 13px; color: #007bff; font-weight: bold; text-transform: uppercase;")
        layout.addWidget(lbl_title)
        
        lbl_message = QLabel(message)
        lbl_message.setWordWrap(True)
        lbl_message.setAlignment(Qt.AlignCenter)
        layout.addWidget(lbl_message)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)
        
        self.btn_file = QPushButton("ファイルを指定")
        self.btn_file.clicked.connect(lambda: self.done(self.FILE))
        
        self.btn_folder = QPushButton("フォルダを指定")
        self.btn_folder.clicked.connect(lambda: self.done(self.FOLDER))
        
        self.btn_cancel = QPushButton("キャンセル")
        self.btn_cancel.setObjectName("btn_cancel")
        self.btn_cancel.clicked.connect(self.reject)
        
        btn_layout.addWidget(self.btn_file)
        btn_layout.addWidget(self.btn_folder)
        btn_layout.addWidget(self.btn_cancel)
        
        layout.addLayout(btn_layout)
        outer_layout.addWidget(self.container)

    def showEvent(self, event):
        """表示時にフェードインとスライドのアニメーションを実行"""
        super().showEvent(event)
        self.fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self.fade_anim.setDuration(350)
        self.fade_anim.setStartValue(0)
        self.fade_anim.setEndValue(1)
        self.fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        
        self.pos_anim = QPropertyAnimation(self, b"pos")
        self.pos_anim.setDuration(400)
        curr_pos = self.pos()
        self.pos_anim.setStartValue(QPoint(curr_pos.x(), curr_pos.y() + 15))
        self.pos_anim.setEndValue(curr_pos)
        self.pos_anim.setEasingCurve(QEasingCurve.OutCubic)
        
        self.fade_anim.start()
        self.pos_anim.start()

# 他プロジェクトでQMessageBoxとして利用できるようにエイリアスを用意
QMessageBox = CustomMessageBox

# --- 単体での起動テスト用デモブロック ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 1. 情報通知のテスト（薄青）
    QMessageBox.information(None, "通知", "処理が正常に完了しました。")
    
    # 2. 確認ダイアログのテスト（薄青）
    ans = QMessageBox.question(None, "確認", "続行しますか？")
    if ans == QMessageBox.Yes:
        # 3. 警告のテスト（薄赤）
        QMessageBox.warning(None, "警告", "重要な処理を開始します。")
    else:
        # 4. エラーのテスト（薄赤）
        QMessageBox.critical(None, "エラー", "処理がキャンセルされました。")
