# 三位一体パッチ型紙（レシピ）作成ガイド：汎用データ展開エンジン

このドキュメントでは、**三位一体パッチマネージャー**で使用する「レシピ（*.init.json）」の書き方を解説します。
本システムは、共通のマスターデータ（倉庫）から、特定の環境（ターゲット）を動的に生成・加工・パッチ適用するための汎用エンジンです。

---

## 1. 基本構造 (Root)

レシピは標準的な JSON 形式で記述します。

```json
{
  "recipe_name": "プロジェクト環境展開（標準セット）",
  "target_root": "C:/Projects/Instance_$1",
  "encoding": "utf-8",
  "steps": [
    ...
  ]
}
```

| キー | 説明 |
| :--- | :--- |
| `recipe_name` | マネージャー上で識別するためのレシピ名称です。 |
| `target_root` | **最重要。** データの展開先（適用先）となるベースパスです。`$1` を記述した箇所は、実行時に入力された引数（IDや名前）で動的に置換されます。 |
| `encoding` | テキスト置換時に使用する文字コード。現代のシステムなら `utf-8`、レガシーシステムなら `shift_jis` などを指定します。 |
| `steps` | 実行する処理（ステップ）のリストです。定義された順序で直列に実行されます。 |

---

## 2. 実行ステップの定義 (Steps)

### A. ディレクトリ同期 (`copy_directory`)
指定したディレクトリの構造をターゲットへ物理コピーします。

```json
{
  "action": "copy_directory",
  "source": "E:/Master_Repo/Base_System/core_files",
  "destination_relative": "config"
}
```
*   **source** (または **source_relative**): コピー元データの絶対パス（フルパス）を直接指定します。
*   **destination_relative**: `target_root` 内の展開先相対パス。
*   **仕様**: 展開先に既存のデータがある場合は削除され、指定したソースの内容で完全に同期されます。

### B. 文字列置換 (`text_replace`)
展開後のファイルに含まれる特定のトークンを、環境固有の値に書き換えます。

```json
{
  "action": "text_replace",
  "target_file": "config/settings.json",
  "replacements": [
    ["{{INSTANCE_ID}}", "$1"],
    ["/old/path", "/new/path/$1"]
  ]
}
```
*   **target_file**: 置換対象のファイルパス（`target_root` からの相対）。
*   **replacements**: `[検索文字列, 置換文字列]` の二次元配列です。
*   **$1 の利用**: 置換文字列内でも `$1` を使用でき、引数を反映させた動的な書き換えが可能です。
*   **保護機能**: 最初の処理時に `.orig` 拡張子でバックアップが自動生成されます。

---

## 3. 実践サンプル：開発環境の個別展開

引数（$1）に `UserA` と入力した場合に、専用の開発ディレクトリを構築する例です。

```json
{
  "recipe_name": "開発者用サンドボックス構築",
  "target_root": "D:/Dev/Environment_$1",
  "encoding": "utf-8",
  "steps": [
    {
      "action": "copy_directory",
      "source_relative": "Master_Repo/Base_System",
      "destination_relative": "core"
    },
    {
      "action": "text_replace",
      "target_file": "core/env_vars.sh",
      "replacements": [
        ["EXPORT_USER=default", "EXPORT_USER=$1"],
        ["/tmp/logs", "/tmp/logs/$1"]
      ]
    }
  ]
}
```

---

## 4. 設計のヒント

1.  **インスタンス化の自動化**: `target_root` に `$1` を含めることで、同じレシピを使い回して無数の個別環境（インスタンス）を生成できます。
2.  **安全なパッチ管理**: `.orig` ファイルによる「工場出荷時状態」への復元（ロールバック）機能が標準搭載されているため、大胆な書き換えが可能です。
3.  **パスの記述**: JSON内ではOSを問わず動作しやすい `/`（フォワードスラッシュ）の使用を推奨します。

この「レシピのレシピ」をマスターすることで、あらゆる定型的なデータセットアップ業務を、強力な動的エンジンへと昇華させることができます。
