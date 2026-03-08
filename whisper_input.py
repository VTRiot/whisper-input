#!/usr/bin/env python3
"""
whisper_input.py
F9押下でマイクON→録音→離したら文字起こし→自動貼り付け
HRD-V2 (RTX 3060 / Ubuntu 24.04) 向け
"""

import sounddevice as sd
import numpy as np
import tempfile
import wave
import os
import time
import threading
import subprocess
import pyperclip
from pynput import keyboard
from faster_whisper import WhisperModel

# ========== 設定 ==========
MODEL_SIZE   = "large-v3"
DEVICE_TYPE  = "cuda"
COMPUTE_TYPE = "float16"
SAMPLE_RATE  = 16000
CHANNELS     = 1
HOTKEY       = keyboard.Key.f9  # 録音トリガーキー
DEVICE_INDEX = None
PASTE_DELAY  = 0.3  # 貼り付けまでの待機秒数（短すぎると失敗することがある）
# ==========================


def save_wav(audio_data: np.ndarray, filepath: str):
    with wave.open(filepath, 'w') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        pcm = (audio_data * 32767).astype(np.int16)
        wf.writeframes(pcm.tobytes())


def transcribe(model: WhisperModel, filepath: str) -> str:
    segments, info = model.transcribe(
        filepath,
        language="ja",
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500)
    )
    return "".join([seg.text for seg in segments]).strip()


def do_transcribe(model, recording):
    """文字起こし→クリップボード→自動貼り付け"""
    if not recording:
        print("（音声なし）\n")
        return

    audio_data = np.concatenate(recording, axis=0)
    duration = len(audio_data) / SAMPLE_RATE
    print(f"録音時間: {duration:.1f}秒 → 文字起こし中...", end="", flush=True)

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmpfile = f.name
    save_wav(audio_data, tmpfile)

    try:
        text = transcribe(model, tmpfile)
    finally:
        os.unlink(tmpfile)

    if text:
        pyperclip.copy(text)
        print(f" 完了")
        print(f"📋 認識結果: {text}\n")
        # 自動貼り付け
        time.sleep(PASTE_DELAY)
        subprocess.run(['xdotool', 'key', '--clearmodifiers', 'ctrl+v'])
    else:
        print(" 完了（テキストなし）\n")


def main():
    print(f"モデル読み込み中: {MODEL_SIZE} ({DEVICE_TYPE}/{COMPUTE_TYPE})")
    model = WhisperModel(MODEL_SIZE, device=DEVICE_TYPE, compute_type=COMPUTE_TYPE)
    print(f"準備完了。F9を押しながら話してください。Ctrl+Cで終了。\n")

    recording = []
    is_recording = threading.Event()
    stream = None
    stream_lock = threading.Lock()

    def audio_callback(indata, frames, time_info, status):
        if status:
            print(f"[audio] {status}")
        if is_recording.is_set():
            recording.append(indata.copy())

    def on_press(key):
        nonlocal stream
        if key == HOTKEY and not is_recording.is_set():
            recording.clear()
            # マイクをここで初めてオープン
            with stream_lock:
                stream = sd.InputStream(
                    samplerate=SAMPLE_RATE,
                    channels=CHANNELS,
                    dtype="float32",
                    device=DEVICE_INDEX,
                    callback=audio_callback
                )
                stream.start()
            is_recording.set()
            print("🎤 録音中...", end="", flush=True)

    def on_release(key):
        nonlocal stream
        if key == HOTKEY and is_recording.is_set():
            is_recording.clear()
            # マイクをここでクローズ
            with stream_lock:
                if stream is not None:
                    stream.stop()
                    stream.close()
                    stream = None
            print(" 停止")
            # 文字起こしを別スレッドで実行
            t = threading.Thread(target=do_transcribe, args=(model, list(recording)))
            t.daemon = True
            t.start()

    with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
        try:
            listener.join()
        except KeyboardInterrupt:
            print("\n終了します。")


if __name__ == "__main__":
    main()
