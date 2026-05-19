# 三位一体パッチレシピ作成ガイド：汎用データ展開エンジン

このドキュメントでは、**ファイルマネージャー**で使用する「レシピ（*.json）」の書き方を解説します。
本システムは、共通のマスターデータ（倉庫）から、特定の環境（ターゲット）を動的に生成・加工・パッチ適用するための汎用エンジンです。

---

## 1. 基本構造 (Root)

レシピは標準的な JSON 形式で記述します。

```json
{
  "recipe_name": "プロジェクト環境展開（標準セット）",
  "target_root": "E:/Projects/Instance_{1}",
  "encoding": "shift_jis",
  "steps": [
    ...
  ]
}
```

| キー | 説明 |
| :--- | :--- |
| `recipe_name` | マネージャー上で識別するためのレシピ名称です。 |
| `target_root` | **最重要。** データの展開先となるベースパスです。`{1}` などの記号は、実行時に入力された引数で動的に置換されます。 |
| `encoding` | テキスト操作時の文字コードを指定します（デフォルト: shift_jis）。 |

---

## 2. 実行ステップの定義 (Steps)

### A. ディレクトリ同期 (`copy_directory`)
指定したディレクトリ構造をターゲットへ物理コピー（同期）します。

```json
{
  "action": "copy_directory",
  "source": "E:/Assets/Train_Data",
  "destination_relative": "Vehicle",
  "backup": false
}
```
*   **source**: コピー元の絶対パス。
*   **destination_relative**: 展開先の相対パス。既存データは削除され、ソースと完全に一致させます。
*   **backup**: `true` の場合、上書き前に既存フォルダを `.orig_dir` として退避します。

### B. ファイルコピー (`copy_file`)
特定のファイルを1つだけコピーします。

```json
{
  "action": "copy_file",
  "source": "E:/Assets/Config/Ats64.dll",
  "destination_relative": "Ats64.dll",
  "backup": false
}
```
*   **backup**: `true` の場合、上書き前に既存ファイルを `.orig` として退避します。

### C. 削除 (`delete`)
ファイルまたはフォルダを削除します。

```json
{
  "action": "delete",
  "target_relative": "Old_Files/temp.txt",
  "backup": true
}
```
*   **backup**: `true`（デフォルト）の場合、削除せず末尾に `.orig` を付けてリネーム退避します。これにより復元が可能です。

### D. 名前変更 (`rename`)
ファイルまたはフォルダの名前を変更します。

```json
{
  "action": "rename",
  "source_relative": "Ats64.dll",
  "destination_relative": "Ats64.dll.bak",
  "backup": true
}
```
*   **backup**: `true`（デフォルト）の場合、変更前に変更元のファイル・フォルダおよび変更先の競合ファイルを自動退避し、復元時に安全に元の名前に戻します。

### E. 切り取り/移動 (`move`)
ファイルまたはフォルダを別のパスへ移動（切り取り）します。

```json
{
  "action": "move",
  "source_relative": "Ats64.dll",
  "destination_relative": "Backup/Ats64.dll",
  "backup": true
}
```
*   **backup**: `true`（デフォルト）の場合、移動前に移動元のファイルおよび移動先の競合ファイルを自動退避し、復元時に安全に元の位置へ戻します。

### F. 文字列置換 (`text_replace`)
ファイル内の文字列を書き換えます。

```json
{
  "action": "text_replace",
  "target_file": "Vehicle.txt",
  "regex": false,
  "backup": true,
  "replacements": [
    ["検索文字列", "置換文字列（{M}や{S1}が利用可）"]
  ]
}
```
*   **regex**: `true` にすると正規表現による置換が可能です。
*   **backup**: `false` にするとバックアップを作成しません（デフォルト `true`）。

### G. テキスト追記 (`text_append`)
ファイルの末尾にテキストを追加します。

```json
{
  "action": "text_append",
  "target_file": "Vehicle.txt",
  "text": "新しい設定行の追加",
  "backup": true
}
```

---

## 3. 引数（{M}, {S1}, {S2}）の活用
レシピ内の `target_root` および各ステップのパス、置換文字列の中に `{M}` や `{S1}`, `{S2}` と記述することで、実行時にユーザーが入力した値を動的に流し込むことができます。

*   **入力のルール**:
    *   **メイン引数 {M}**: メイン引数入力欄に入力します（カンマ区切りで一括適用が可能）。
    *   **サブ引数 1 {S1}**: サブ引数1入力欄に入力します。
    *   **サブ引数 2 {S2}**: サブ引数2入力欄に入力します。

これにより、1つのレシピから、引数の組み合わせ次第で無限のバリエーションのパッチ生成・環境展開が可能になります。
