#!/usr/bin/env bash
# Makes the Python environment and downloads the model (about 5 GB, plus PyTorch). Safe to run again.
set -euo pipefail
DATA=${VOICE_REPLIES_HOME:-$HOME/.local/share/voice-replies}
command -v uv >/dev/null || { echo "uv is needed: https://docs.astral.sh/uv/getting-started/installation/"; exit 1; }
mkdir -p "$DATA"
PY=$DATA/venv/bin/python
[ -x "$PY" ] || uv venv -q --python 3.12 "$DATA/venv"
pip() { uv pip install --python "$PY" "$@"; }
if [ -e /dev/kfd ]; then # AMD on Linux
  pip torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/rocm7.2
elif [ "$(uname)" = Linux ] && ! command -v nvidia-smi >/dev/null; then
  echo "No GPU found: it will run on the CPU and be slow."
  pip torch==2.11.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cpu
else
  pip torch==2.11.0 torchaudio==2.11.0
fi
pip voxcpm==2.0.3 soundfile
"$PY" - "$DATA/VoxCPM2" <<'PYEOF'
import sys, torch
from huggingface_hub import snapshot_download
snapshot_download("openbmb/VoxCPM2", local_dir=sys.argv[1], allow_patterns=["*.json", "*.safetensors", "*.pth", "*.model", "*.txt", "*.py"])
print("GPU:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none")
PYEOF
echo "Done. Try: cvoice say \"Hello\""
