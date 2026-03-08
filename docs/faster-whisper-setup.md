# faster-whisper 音声入力セットアップ手順書

## What / Why / How（概要）

| | 内容 |
|--|------|
| **What** | Ubuntu上でfaster-whisperを使い、F9長押しで音声録音→文字起こし→Claude.aiのテキストボックスへ自動貼り付けする環境を構築する |
| **Why** | Claude.aiへのプロンプト入力を音声でできるようにする。キーボード入力より速く、思考をそのまま流し込める |
| **How** | faster-whisper（GPU推論）+ pynput（キーボード監視）+ xdotool（自動貼り付け）を組み合わせ、Pythonスクリプトで一体化する |

---

## 前提環境

| 項目 | 内容 |
|------|------|
| OS | Ubuntu 24.04 LTS |
| GPU | NVIDIA RTX 3060 12GB（CUDA対応GPU必須） |
| NVIDIAドライバ | インストール済み（`nvidia-smi`で確認できること） |
| Python | 3.12系（`python3 --version`で確認） |

**事前確認コマンド：**

```bash
nvidia-smi        # GPU・CUDAバージョン確認
python3 --version # Python バージョン確認
```

---

## Step 1: システムパッケージのインストール

**What:** 音声処理・クリップボード・マウス/キー操作に必要なシステムライブラリを入れる  
**Why:** faster-whisperの音声デコードにffmpegが必要。xclipはクリップボード操作、portaudioはマイク録音ライブラリの依存。xdotoolはキー送信（自動貼り付け）に使う  
**How:**

```bash
sudo apt update
sudo apt install -y ffmpeg xclip portaudio19-dev xdotool
```

---

## Step 2: Python仮想環境（venv）の構築

**What:** Pythonの依存パッケージをシステムから分離した仮想環境に入れる  
**Why:** Ubuntu 24.04はPEP 668によりシステムPythonへの直接pip installが禁止されている。venvで隔離すれば問題なくインストールできる  
**How:**

```bash
# venvパッケージのインストール（Ubuntu 24.04では別途必要）
sudo apt install -y python3.12-venv

# 作業ディレクトリとvenv作成
mkdir -p ~/whisper-input
python3 -m venv ~/whisper-input/venv

# venv有効化
source ~/whisper-input/venv/bin/activate
```

プロンプトが `(venv)` に変わればvenv有効化済み。

---

## Step 3: Pythonパッケージのインストール

**What:** 音声録音・文字起こし・ホットキー監視に必要なPythonライブラリを入れる  
**Why:** 各ライブラリの役割は下表のとおり  
**How:**

```bash
pip install faster-whisper sounddevice numpy pyperclip pynput
```

| ライブラリ | 役割 |
|-----------|------|
| faster-whisper | OpenAI Whisperの高速実装。CTranslate2エンジンでGPU推論 |
| sounddevice | マイク録音（PortAudio経由） |
| numpy | 音声データの配列処理 |
| pyperclip | クリップボード操作 |
| pynput | キーボード監視（root不要） |

---

## Step 4: CUBLASライブラリのインストール

**What:** NVIDIA GPUでの行列演算ライブラリを入れる  
**Why:** faster-whisperのGPU推論はlibcublas.so.12を必要とするが、NVIDIAドライバだけでは含まれない場合がある。ないと実行時エラーになる  
**How:**

```bash
sudo apt install -y libcublas12
```

---

## Step 5: スクリプトの配置

**What:** 音声入力スクリプト本体を配置する  
**Why:** venv内で動作するスクリプトを定位置に置くことで、起動スクリプトやスタートアップ登録が安定する  
**How:**

`whisper_input.py` を `~/whisper-input/` に配置する。

```bash
# ダウンロードフォルダから配置（日本語ロケールの場合）
cp ~/ダウンロード/whisper_input.py ~/whisper-input/
```

---

## Step 6: スクリプトの動作確認

**What:** 初回起動してモデルダウンロードと動作確認を行う  
**Why:** 初回はlarge-v3モデル（約3GB）のダウンロードが走る。ここで動作確認しておくことで、自動起動登録後の問題切り分けが容易になる  
**How:**

```bash
source ~/whisper-input/venv/bin/activate
python3 ~/whisper-input/whisper_input.py
```

初回は以下のような表示でダウンロードが走る（数分かかる）：

```
モデル読み込み中: large-v3 (cuda/float16)
準備完了。F9を押しながら話してください。Ctrl+Cで終了。
```

**動作テスト：**

1. Claude.aiをブラウザで開き、テキストボックスをクリック
2. **F9を押しながら話す**
3. **F9を離す** → 文字起こし開始
4. 数秒後、テキストボックスに自動貼り付けされる

確認できたら `Ctrl+C` で終了。

---

## Step 7: スタートアップ登録（ログイン時自動起動）

**What:** ログイン時にwhisper_input.pyが自動起動するよう登録する  
**Why:** 毎回手動でvenvを有効化してスクリプトを起動する手間をなくす  
**How:**

```bash
# スタートアップアプリケーションGUIを開く
gnome-session-properties
```

GUIが開いたら「追加」ボタンを押して以下を入力：

| 項目 | 入力内容 |
|------|---------|
| 名前 | Whisper Input |
| コマンド | `bash -c "sleep 5 && source /home/ユーザー名/whisper-input/venv/bin/activate && python3 /home/ユーザー名/whisper-input/whisper_input.py"` |
| 説明 | 音声入力（任意） |

`sleep 5` はログイン直後のデスクトップ読み込み完了を待つため。

「追加」→ウィンドウを閉じる。

**ログアウト→ログインして自動起動確認：**

```bash
ps aux | grep whisper
```

`whisper_input.py` が表示されれば自動起動成功。

---

## 使い方まとめ

| 操作 | 動作 |
|------|------|
| F9押しながら話す | マイクON・録音開始 |
| F9を離す | マイクOFF・文字起こし開始 |
| 数秒後 | Claude.aiのテキストボックスに自動貼り付け |

**ポイント：**
- 貼り付け先（Claude.aiのテキストボックス）にフォーカスを当ててからF9を押す
- バックグラウンドで常駐しているので、ターミナルは開かなくてよい

---

## トラブルシュート

### `externally-managed-environment` エラー

venvを使わずpipを実行した場合に発生。Step 2のvenv構築からやり直す。

### `python3-venv` がないエラー

```bash
sudo apt install -y python3.12-venv
```

### `Library libcublas.so.12 is not found` エラー

```bash
sudo apt install -y libcublas12
```

### マイクが認識されない

```bash
python3 -c "import sounddevice as sd; print(sd.query_devices())"
```

デバイス一覧を確認し、`whisper_input.py` の `DEVICE_INDEX` に番号を指定する。

### 自動起動しない

```bash
ps aux | grep whisper
```

プロセスがなければ手動で起動して動作確認後、スタートアップ登録のコマンドを見直す。パス内のユーザー名が正しいか確認。

---

## スクリプト設定一覧（whisper_input.py）

| 設定項目 | デフォルト | 説明 |
|---------|-----------|------|
| `MODEL_SIZE` | `large-v3` | モデルサイズ。small/medium/large-v3から選択 |
| `DEVICE_TYPE` | `cuda` | 推論デバイス。GPUがない場合はcpu |
| `COMPUTE_TYPE` | `float16` | 精度。float16（GPU推奨）またはint8 |
| `HOTKEY` | `keyboard.Key.f9` | 録音トリガーキー |
| `PASTE_DELAY` | `0.3` | 文字起こし後の貼り付けまでの待機秒数 |
| `DEVICE_INDEX` | `None` | マイクデバイス番号。Noneでデフォルト |

### モデルサイズの目安（RTX 3060 12GB）

| モデル | VRAM | 速度 | 精度 |
|--------|------|------|------|
| small | ~1GB | 爆速 | △ |
| medium | ~3GB | 速い | ○ |
| large-v3 | ~6GB | 速い | ◎ |

---

*作成日: 2026-03-08*  
*対象環境: Ubuntu 24.04 / NVIDIA RTX 3060 / Python 3.12*
