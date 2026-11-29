"""Path dan konstanta bersama. Semua nilai datang dari env yang di-set Electron."""
import os
from pathlib import Path

EXE = ".exe" if os.name == "nt" else ""
ENGINE = Path(os.environ.get("CUANVID_ENGINE", Path(__file__).resolve().parent.parent))
DATA = Path(os.environ.get("CUANVID_DATA", Path.home() / ".cuanvid"))
DEFAULT_OUTPUT = Path(os.environ.get("CUANVID_OUTPUT", Path.home() / "Videos" / "CUANVID"))
TOKEN = os.environ.get("CUANVID_TOKEN", "")

BIN = ENGINE / "bin"
FFMPEG = BIN / f"ffmpeg{EXE}"
FFPROBE = BIN / f"ffprobe{EXE}"
DENO = BIN / f"deno{EXE}"
YUNET = ENGINE / "models" / "face_detection_yunet_2023mar.onnx"
FONTS = ENGINE / "fonts"
DB_PATH = DATA / "cuanvid.db"
SCHEMA = Path(__file__).resolve().parent / "schema.sql"

NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW

# yt-dlp mencari deno & ffmpeg di PATH: taruh folder bin app paling depan.
os.environ["PATH"] = str(BIN) + os.pathsep + os.environ.get("PATH", "")

# Provider AI: Groq/Gemini/OpenRouter punya endpoint kompatibel OpenAI
# (chat completions). Claude memakai API asli Anthropic (Messages API),
# ditandai "api": "anthropic" dan ditangani khusus di detect.py & server.py.
PROVIDERS = {
    "groq": {
        "label": "Groq",
        "base": "https://api.groq.com/openai/v1",
        "models": ["openai/gpt-oss-120b", "llama-3.3-70b-versatile", "openai/gpt-oss-20b"],
        "key_url": "https://console.groq.com/keys",
    },
    "gemini": {
        "label": "Gemini",
        "base": "https://generativelanguage.googleapis.com/v1beta/openai",
        "models": ["gemini-2.5-flash", "gemini-2.5-pro"],
        "key_url": "https://aistudio.google.com/apikey",
    },
    "openrouter": {
        "label": "OpenRouter",
        "base": "https://openrouter.ai/api/v1",
        "models": ["openrouter/free"],
        "key_url": "https://openrouter.ai/keys",
    },
    "claude": {
        "label": "Claude",
        "api": "anthropic",
        "base": "https://api.anthropic.com",
        "models": ["claude-sonnet-5-5", "claude-haiku-5-5", "claude-opus-5-5"],
        "key_url": "https://console.anthropic.com/settings/keys",
    },
    "muse": {
        "label": "Muse AI (Meta)",
        "base": "https://api.meta.ai/v1",
        "models": ["muse-spark-1.3", "muse-wonder-1.0", "muse-spark-1.2"],
        "key_url": "https://dev.meta.ai",
    },
    "9router": {
        "label": "9Router (Lokal)",
        "base": "http://127.0.0.1:20128/v1",
        "models": ["apm/claude-sonnet-4-6-free"],
        "key_url": "http://localhost:20128",
        "local": True,
    },
}
GROQ_STT_MODEL = "whisper-large-v3-turbo"
GITHUB_REPO = "windachan762-cell/CUANVID"
