# ビルド環境構築ガイド (備忘録)

このドキュメントは、Pythonスクリプト（PySide6/PyQt等）をPyInstallerで実行ファイル（.exe）化し、バージョン管理や外部リソースの配置を自動化するための環境構築手順をまとめたものです。

## 1. 構成ファイル

ビルド環境は主に以下のファイルとディレクトリで構成されます。

```text
Repository/
├── build/              # ビルド中間ファイル (自動生成)
├── dist/               # ビルド成果物 (.exe) (自動生成)
├── icon/               # アプリケーションアイコン (.ico)
├── build.py            # ビルドスクリプト
└── version.json        # バージョン情報
```

ビルドプロセスにおいて、これらは重要な役割を果たします。

1.  **`version.json`**: バージョン情報やメタデータを保持する。
2.  **`icon/`**: アプリケーション用アイコン（`.ico`）。
3.  **`build.py`**: ビルドプロセスを制御するメインスクリプト。
4.  **アプリ本体 (`app_path` 関数)**: 実行ファイル化された際のパス解決を正しく行う。

---

## 2. version.json の作成

プロジェクトのルートに配置します。

```json
{
    "version": "1.0.0",
    "build": 0,
    "company": "Your Company Name",
    "copyright": "Copyright (C) 2026 Your Name",
    "description": "App Description"
}
```

アプリのバージョンによってversionを書き換え、ビルドごとにbuild番号をカウントアップします（build番号はexeのプロパティ詳細でのみ確認可能です）。

---

## 3. アイコン設定

アプリケーションのアイコンは `icon/` ディレクトリに管理し、以下の手順で指定します。

### 指定方法
`build.py` の PyInstaller コマンド引数に `--icon` オプションを追加します。

```python
cmd = [
    # ... 他の引数 ...
    '--icon=icon/app_icon.ico',
    # ...
]
```

### 注意点
- **形式**: Windows のビルドでは必ず `.ico` 形式を指定してください。
- **リソース**: アプリ内（GUI等）でアイコンを表示する場合は、必ず `resource_path("icon/app_icon.png")` を使用してパスを解決してください。また、`build.py` でアイコンフォルダを `--add-data` に含める必要があります。

---

## 4. build.py の作成

PyInstallerをラップし、以下の機能を提供します：
- `version.json` からWindows用の `version_info.txt` を自動生成。
- 中間ファイルを `build/` ディレクトリに集約。
- アイコンフォルダや `version.json` を実行ファイル内部に同梱 (`--add-data`)。
- ビルド後の成果物（exe）と同じ階層に外部フォルダ（Recipe等）を自動コピー。

### 推奨コードテンプレート

```python
import json
import os
import subprocess
import sys
import shutil

def create_version_info():
    """version.json から PyInstaller 用のバージョン情報ファイルを生成します。"""
    if not os.path.exists('build'): os.makedirs('build')
    with open('version.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    version = data['version']
    build_num = data.get('build', 0)
    ver_parts = version.split('.')
    while len(ver_parts) < 3: ver_parts.append('0')
    ver_tuple = (int(ver_parts[0]), int(ver_parts[1]), int(ver_parts[2]), int(build_num))
    ver_str = f"{version}.{build_num}"
    
    info = f"""
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={ver_tuple}, prodvers={ver_tuple},
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)
    ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', r'{data["company"]}'),
        StringStruct('FileDescription', r'{data["description"]}'),
        StringStruct('FileVersion', r'{ver_str}'),
        StringStruct('InternalName', 'App_Name'),
        StringStruct('LegalCopyright', r'{data["copyright"]}'),
        StringStruct('OriginalFilename', 'App_Name.exe'),
        StringStruct('ProductName', r'{data["description"]}'),
        StringStruct('ProductVersion', r'{ver_str}')])
      ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    with open(os.path.join('build', 'version_info.txt'), 'w', encoding='utf-8') as f:
        f.write(info.strip())

def build():
    if not os.path.exists('build'): os.makedirs('build')
    create_version_info()

    vinfo_abs = os.path.abspath(os.path.join('build', 'version_info.txt'))
    vjson_abs = os.path.abspath('version.json')
    vicon_abs = os.path.abspath(os.path.join('icon', 'app_icon.ico'))
    vicon_dir_abs = os.path.abspath('icon')
    
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile', '--windowed', '--clean',
        f'--icon={vicon_abs}',
        f'--add-data={vjson_abs};.',
        f'--add-data={vicon_dir_abs};icon',
        f'--version-file={vinfo_abs}',
        '--distpath=dist', '--specpath=build', '--workpath=build',
        '--name=Your_App_Name',
        'main_script.py'
    ]

    try:
        subprocess.run(cmd, check=True)
        # 外部フォルダのコピー処理 (exeと同じ階層に配置したい場合)
        for external_dir in ['Recipe', 'Asset']:
            if os.path.exists(external_dir):
                dst = os.path.join('dist', external_dir)
                if os.path.exists(dst): shutil.rmtree(dst)
                shutil.copytree(external_dir, dst)
        print("\nBuild successful!")
    except subprocess.CalledProcessError:
        print("\nBuild failed.")

if __name__ == '__main__':
    build()
```

---

## 5. アプリ本体でのパス解決 (`resource_path` と `app_path`)

実行ファイル（特に `--onefile`）化されると、同梱されたファイルは一時ディレクトリに展開されます。内部ファイルと外部ファイルを使い分ける必要があります。

```python
def resource_path(relative_path):
    """ビルド時に内部に同梱されたリソース（一時フォルダ）のパスを返します。"""
    if getattr(sys, 'frozen', False):
        # exe内部に同梱されたファイルの展開先
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def app_path(relative_path):
    """実行ファイル（.exe）と同じ階層の外部ファイルのパスを返します。"""
    if getattr(sys, 'frozen', False):
        # exe実行時：exeのあるディレクトリ
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

# 使用例
icon_path = resource_path("icon/app_icon.png") # 同梱リソース
version_path = resource_path("version.json")   # 同梱リソース
settings_path = app_path("settings.json")      # 外部ファイル（ユーザー設定等）
recipe_path = app_path("Recipe")               # 外部フォルダ
```

## 6. ビルド実行

```powershell
# PyInstallerが未インストールの場合は：
# py -m pip install pyinstaller

# ビルド実行
py build.py
```

成果物は `dist/` フォルダ内に生成されます。ビルド出力先のサブフォルダ階層（例: `dist/アプリ名/`）を変更したい場合は、`build.py` 内の `--distpath` 引数を適宜書き換えてください。

## 7. 推奨される .gitignore 設定


ソース管理（Git）を行う際は、以下のディレクトリは自動生成されるため、`.gitignore` に含めて追跡対象外に設定してください。

```text
# 自動生成されたディレクトリ
/build/          # 中間ファイル
/dist/           # 実行ファイル成果物
__pycache__/     # Pythonキャッシュ
```

これらのディレクトリを含めないことで、リポジトリの肥大化を防ぎ、常にクリーンな状態を保つことができます。
つことができます。
