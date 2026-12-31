#!/bin/bash
# One-time setup for the free local AI stack (LLM + speech-to-text + text-to-speech).
# Run from the project root:  ./scripts/setup-local-ai.sh
set -e
cd "$(dirname "${BASH_SOURCE[0]}")/.."
source .venv/bin/activate

MODEL=$(grep -E '^OLLAMA_MODEL=' .env 2>/dev/null | head -1 | cut -d= -f2 | tr -d '"')
MODEL="${MODEL:-llama3.2}"
VOICE=$(grep -E '^PIPER_VOICE=' .env 2>/dev/null | head -1 | cut -d= -f2 | tr -d '"')
VOICE="${VOICE:-en_US-lessac-medium}"
WHISPER=$(grep -E '^WHISPER_MODEL=' .env 2>/dev/null | head -1 | cut -d= -f2 | tr -d '"')
export WHISPER_MODEL="${WHISPER:-base.en}"

command -v ollama >/dev/null || { echo "Ollama not found. Install from https://ollama.com"; exit 1; }

echo "==> Pulling LLM: $MODEL (one-time download)"
ollama pull "$MODEL"

echo "==> Downloading Kokoro, the natural voice (one-time, ~350 MB) into voices/"
mkdir -p voices
KOKORO=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
fetch() {  # file, expected SHA-256: skipped when already complete, rejected when it doesn't match
  if ! echo "$2  voices/$1" | sha256sum --check --status 2>/dev/null; then
    curl -fL --progress-bar -o "voices/$1.part" "$KOKORO/$1"
    echo "$2  voices/$1.part" | sha256sum --check --status || { echo "voices/$1 is damaged, please run this again"; exit 1; }
    mv "voices/$1.part" "voices/$1"
  fi
}
fetch kokoro-v1.0.onnx 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
fetch voices-v1.0.bin bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d

echo "==> Downloading Piper, the fallback voice: $VOICE (one-time, ~60MB) into voices/"
mkdir -p voices
( cd voices && python -m piper.download_voices "$VOICE" )

echo "==> Downloading speech-to-text model: $WHISPER_MODEL (one-time)"
python -c "import os; from faster_whisper import WhisperModel; WhisperModel(os.environ['WHISPER_MODEL'], device='cpu', compute_type='int8'); print('Whisper ready.')"

echo "All set. Start the app with ./scripts/run.sh"
