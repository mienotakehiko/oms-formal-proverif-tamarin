# B1 新規OS環境でのコールド再現 — 作業者メモ（記入用）

以下はA/B1の提出済み環境JSONから確認できる事項と、実施者にしか分からない事項を分離した記録です。`【記入】`を実際の記録に基づいて記入してください。推測の日付やコマンドは書かないでください。

## A / B1 実測済み環境

| 内容 | A | B1 |
|---|---|---|
| 実行環境 | WSL2 Linux | **新規OS環境によるコールド再現（実施者申告）** |
| Kernel | `5.15.153.1-microsoft-standard-WSL2` | `6.18.54.1-microsoft-standard-WSL2` |
| CPU | x86_64 | x86_64 |
| Python | 3.14.6 | 3.14.6 |
| Tamarin SHA-256 | `9d3fcbaa65aeea244cff5b8074338d129427161cc8b02e5aee72d30ee072acc9` | 同左 |
| Maude SHA-256 | `9dd4044e693944aae97ad72086bc70275fa34bf635f9b377a5b2100bf3ed8655` | 同左 |

B1環境記録取得UTC：`2026-11-06T11:44:58.872574+00:00`（**OS導入日ではない**）。

## 実施者が記入する内容

- B1に使用したWSLディストリビューション登録名（`wsl -l -v` の表示）：** OMS-Cold-2404 **
- `cat /etc/os-release` に記載されたOS名・版：**　Ubuntu 24.04.4 LTS **
- B1用の新規OS環境を導入した日付（日本時間）：** 2026.11.6 **
- 導入方法（WSLの新規distro、VM等）：** WSLの新規distro **
- Aで使用したUbuntu環境からB1にコピーしたもの：** 特になし **
- コピーせずB1側で新規に導入した範囲（OS, Python, Tamarin, Maude, pip依存等）：** OS, Python, Tamarin, Maude, pip依存 **
- B1での展開・実行root：`/home/author/oms-cold-check/repo-B`（記録にあるパス。実態と相違あれば修正）
- 未使用の別ディレクトリ、VM、ディストリビューションを使った証拠：** 特になし **

## 確認コマンド（B1を動かしたUbuntu内で実行）

```bash
cat /etc/os-release
uname -a
python3 --version
```

Windows **PowerShell** で実行：

```powershell
wsl -l -v
```

**注意：**これらは現在のOS情報を示すもので、新規OSを導入した正確な日付の証拠にはなりません。導入日が分からなければ不明と記載してください。`wsl -l -v` は別の研究で使う環境名も表示します。提出前に不要な行を削除してください。

署名：＿takehiko mieno＿＿＿＿＿  記入日：＿2026.11.7＿＿＿＿＿
