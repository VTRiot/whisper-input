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
