# ビルド環境構築ガイド (備忘録)

このドキュメントは、Pythonスクリプト（PySide6/PyQt等）をPyInstallerで実行ファイル（.exe）化し、バージョン管理や外部リソースの配置を自動化するための環境構築手順をまとめたものです。

## 0. ディレクトリ構造

```text
Repository/
├── .vscode/            # VSCode設定
├── build/              # ビルド中間ファイル (自動生成)
├── dist/               # ビルド成果物 (.exe) (自動生成)
├── build.py            # ビルドスクリプト
└── version.json        # バージョン情報
```

---

## 1. 構成ファイル

ビルド環境は以下の3つの要素で構成されます。

1.  **`version.json`**: バージョン情報やメタデータを保持する。
2.  **`build.py`**: ビルドプロセスを制御するメインスクリプト。
3.  **アプリ本体 (`app_path` 関数)**: 実行ファイル化された際のパス解決を正しく行う。

---

## 2. version.json の作成

プロジェクトのルートに配置します。

```json
{
    "version": "1.0.0",
    "company": "Your Company Name",
    "copyright": "Copyright (C) 2026 Your Name",
    "description": "App Description"
}
```

アプリのバージョンによってversionを書き換えます。

---

## 3. build.py の作成

PyInstallerをラップし、以下の機能を提供します：
- `version.json` からWindows用の `version_info.txt` を自動生成。
- 中間ファイルを `build/` ディレクトリに集約。
- ビルド後の成果物（exe）と同じ階層に外部フォルダを自動コピー。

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
    ver_parts = version.split('.')
    while len(ver_parts) < 4: ver_parts.append('0')
    ver_tuple = tuple(map(int, ver_parts[:4]))
    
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
        StringStruct('FileVersion', r'{version}'),
        StringStruct('InternalName', 'App_Name'),
        StringStruct('LegalCopyright', r'{data["copyright"]}'),
        StringStruct('OriginalFilename', 'App_Name.exe'),
        StringStruct('ProductName', r'{data["description"]}'),
        StringStruct('ProductVersion', r'{version}')])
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
    
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile', '--windowed', '--clean',
        f'--add-data={vjson_abs};.',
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

## 4. アプリ本体でのパス解決 (`app_path`)

実行ファイル化されると、`__file__` のパスが一時ディレクトリを指すようになるため、以下の関数を使用してパスを解決します。

```python
def app_path(relative_path):
    """実行ファイル（.exe）と同じ階層の外部ファイルからパスを取得します。"""
    if getattr(sys, 'frozen', False):
        # exe実行時：exeのあるディレクトリ
        base_path = os.path.dirname(sys.executable)
    else:
        # スクリプト実行時：スクリプトのあるディレクトリ
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

# 使用例
settings_path = app_path("settings.json")
version_path = app_path("version.json")
```

## 5. ビルド実行

```powershell
# PyInstallerが未インストールの場合は：
# py -m pip install pyinstaller

# ビルド実行
py build.py
```

成果物は `dist/` フォルダ内に生成されます。

## 6. 推奨される .gitignore 設定

ソース管理（Git）を行う際は、以下のディレクトリは自動生成されるため、`.gitignore` に含めて追跡対象外に設定してください。

```text
# 自動生成されたディレクトリ
/build/          # 中間ファイル
/dist/           # 実行ファイル成果物
__pycache__/     # Pythonキャッシュ
```

これらのディレクトリを含めないことで、リポジトリの肥大化を防ぎ、常にクリーンな状態を保つことができます。
