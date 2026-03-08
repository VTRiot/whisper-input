# faster-whisper 手動ON/OFF切り替え環境 セットアップ手順書

## What / Why / How（概要）

| | 内容 |
|--|------|
| **What** | faster-whisperをログイン時に自動起動させず、デスクトップアイコンのダブルクリック1回でON/OFFをトグルできる仕組みを構築する |
| **Why** | ローカルLLM（Ollama等）と同時起動するとVRAMが競合する可能性があるため、必要なときだけwhisperを起動できるよう手動制御に切り替える |
| **How** | トグルシェルスクリプト + .desktopファイル + GNOMEデスクトップアイコン拡張（ding）の組み合わせで実現する |

---

## 前提条件

faster-whisperの基本セットアップ（`~/whisper-input/` 構成）が完了していること。  
→ 参照: 「faster-whisper 音声入力セットアップ手順書」

---

## Step 1: スタートアップ自動起動の削除

**What:** ログイン時のwhisper自動起動を無効化する  
**Why:** 自動起動のままだとローカルモデル使用時にVRAMが競合する。手動制御に切り替えるため自動起動を削除する  
**How:**

```bash
gnome-session-properties
```

GUIが開いたら「Whisper Input」を選択して「削除」ボタンを押す。

---

## Step 2: トグルスクリプトの作成

**What:** 起動中なら停止、停止中なら起動するトグルスクリプトを作る  
**Why:** ON/OFFの状態判定と起動/停止処理を1ファイルにまとめることで、デスクトップアイコンから1クリックで切り替えできるようにする。GUIへの通知（notify-send）で状態変化を視覚的に確認できるようにする  
**How:**

```bash
cat > ~/whisper-input/toggle.sh << 'EOF'
#!/bin/bash

if pgrep -f whisper_input.py > /dev/null; then
    # 動いてたら停止
    pkill -f whisper_input.py
    notify-send "Whisper Input" "🔴 停止しました" --icon=audio-input-microphone-muted
else
    # 止まってたら起動
    source /home/raio/whisper-input/venv/bin/activate
    nohup python3 /home/raio/whisper-input/whisper_input.py > /tmp/whisper.log 2>&1 &
    notify-send "Whisper Input" "🟢 起動しました（F9で録音）" --icon=audio-input-microphone
fi
EOF

chmod +x ~/whisper-input/toggle.sh
```

**動作確認：**

```bash
~/whisper-input/toggle.sh   # 起動（🟢通知が出る）
~/whisper-input/toggle.sh   # 停止（🔴通知が出る）
```

---

## Step 3: .desktopファイルの作成

**What:** デスクトップに配置するランチャーファイルを作る  
**Why:** .desktopファイルはGNOMEがアプリケーション起動に使う標準形式。これを通じてトグルスクリプトをGUIから実行できるようにする  
**How:**

```bash
cat > ~/デスクトップ/whisper-toggle.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=Whisper ON/OFF
Exec=/home/raio/whisper-input/toggle.sh
Icon=audio-input-microphone
Terminal=false
EOF

chmod +x ~/デスクトップ/whisper-toggle.desktop
gio set ~/デスクトップ/whisper-toggle.desktop metadata::trusted true
```

---

## Step 4: GNOMEデスクトップアイコン拡張の有効化

**What:** GNOMEデスクトップ上にファイルアイコンを表示する拡張機能（ding）を有効化する  
**Why:** Ubuntu 24.04 / GNOME 46では、Nautilus（ファイルマネージャー）から`~/デスクトップ`を開いて.desktopファイルをダブルクリックしても、テキストエディタで開かれてしまう仕様になっている。デスクトップアイコン拡張を有効化することで、実際のデスクトップ画面上にアイコンが表示され、ダブルクリックで実行できるようになる  
**How:**

拡張機能のIDを確認：

```bash
gnome-extensions list
```

`ding@rastersoft.com` が一覧にあることを確認して有効化：

```bash
gnome-extensions enable ding@rastersoft.com
```

**ログアウト→ログイン**で拡張が適用される。

---

## Step 5: 動作確認

**What:** デスクトップアイコンからトグルが動作することを確認する  
**Why:** .desktopファイルの信頼設定・拡張機能・スクリプトの実行権限がすべて揃って初めて動作する。各要素が正しく連携しているか確認する  
**How:**

ログイン後、デスクトップ右下付近に「Whisper ON/OFF」アイコンが表示されていることを確認（ding拡張はデスクトップ右下からアイコンを配置する）。

アイコンをダブルクリック → 🟢通知が出ればON成功。

プロセス確認：

```bash
ps aux | grep whisper
```

`whisper_input.py` が表示されれば起動済み。

もう一度ダブルクリック → 🔴通知が出ればOFF成功。

---

## 使い方まとめ

| 操作 | 動作 |
|------|------|
| デスクトップの「Whisper ON/OFF」をダブルクリック | 停止中→起動（🟢通知） |
| デスクトップの「Whisper ON/OFF」をダブルクリック | 起動中→停止（🔴通知） |
| F9押しながら話す（起動中のみ） | マイクON・録音開始 |
| F9を離す | マイクOFF・文字起こし→自動貼り付け |

**運用の目安：**

| 用途 | Whisper状態 |
|------|------------|
| ローカルLLM（Ollama）使用時 | OFF |
| Claude.aiに音声入力したいとき | ON |

---

## トラブルシュート

### ダブルクリックしてもテキストエディタが開く

dingが有効化されていない可能性がある。

```bash
gnome-extensions list | grep ding
gnome-extensions enable ding@rastersoft.com
```

ログアウト→ログインを実行。

### アイコンが見つからない

ding拡張はアイコンをデスクトップ右下から配置する。マルチモニター環境では右側のディスプレイの右下に配置されることがある。

### 通知が出ない

`notify-send` コマンドの確認：

```bash
notify-send "テスト" "通知テスト"
```

通知が出ない場合：

```bash
sudo apt install -y libnotify-bin
```

### 起動したが録音できない

ログを確認：

```bash
cat /tmp/whisper.log
```

venvのパスやモデルのロードエラーが記録されている。

---

*作成日: 2026-03-08*  
*対象環境: Ubuntu 24.04 / GNOME 46 / NVIDIA RTX 3060*  
*前提: faster-whisper音声入力セットアップ手順書の完了*
