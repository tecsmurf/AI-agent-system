"""
Centralized configuration for the AI Agent System.
All constants and tunable parameters live here.
"""

import os

# ─── Paths ──────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
MEMORY_DIR = os.path.join(DATA_DIR, "memory")
LOG_DIR = os.path.join(DATA_DIR, "logs")
PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")
PLUGINS_DIR = os.path.join(BASE_DIR, "app", "plugins")
BENCHMARKS_DIR = os.path.join(DATA_DIR, "benchmarks")
DOCS_DIR = os.path.join(BASE_DIR, "docs")
LEGACY_MEMORY_PATH = os.path.join(BASE_DIR, "app", "memory.json")

# Ensure directories exist
for _dir in [MEMORY_DIR, LOG_DIR, BENCHMARKS_DIR, DOCS_DIR]:
    os.makedirs(_dir, exist_ok=True)

# ─── LLM Settings ──────────────────────────────────────────────────
LLM_MODEL = "qwen3.6"
LLM_PROVIDER = "ollama"            # ollama, openai, groq, anthropic, huggingface
LLM_TEMPERATURE = 0.3
LLM_STREAM = True
LLM_MAX_TOKENS = 2048

# ─── Agent Settings ────────────────────────────────────────────────
MAX_REASONING_STEPS = 5
MAX_RETRY_ATTEMPTS = 2
CONFIDENCE_THRESHOLD = 0.7
LOW_CONFIDENCE_THRESHOLD = 0.3
DEFAULT_PERSONA = "default"         # default, research, coder, analyst, concise
DEFAULT_REASONING_POLICY = "balanced"  # balanced, thorough, fast, cautious

# ─── Session Settings ──────────────────────────────────────────────
SESSION_CONTEXT_WINDOW = 10  # number of past interactions to include

# ─── Validation Settings ───────────────────────────────────────────
MIN_RESULT_LENGTH = 50
RELEVANCE_THRESHOLD = 0.5

# ─── Async Execution ───────────────────────────────────────────────
ASYNC_MAX_WORKERS = 4

# ─── Retry Policy Defaults ─────────────────────────────────────────
DEFAULT_MAX_RETRIES = 2
DEFAULT_RETRY_DELAY = 0.5
RETRY_EXPONENTIAL_BACKOFF = True

# ─── Phase 3: Persistent Memory ───────────────────────────────
VECTOR_STORE_BACKEND = "auto"       # auto, json, chromadb
EMBEDDING_PROVIDER = "auto"         # auto, ollama, openai, tfidf
SEMANTIC_WEIGHT = 0.6               # retrieval ranking weights
IMPORTANCE_WEIGHT = 0.2
RECENCY_WEIGHT = 0.2
MEMORY_DECAY_RATE = 0.05            # importance loss per day
MEMORY_AUTO_INDEX = True            # auto-index interactions into vector store

# ─── Query Preprocessing ───────────────────────────────────────────
ABBREVIATION_MAP = {
    "rag": "retrieval augmented generation",
    "llm": "large language model",
    "ml": "machine learning",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "ai": "artificial intelligence",
    "nn": "neural network",
    "cnn": "convolutional neural network",
    "rnn": "recurrent neural network",
    "gpt": "generative pretrained transformer",
    "bert": "bidirectional encoder representations from transformers",
    "api": "application programming interface",
    "gpu": "graphics processing unit",
    "tpu": "tensor processing unit",
    "rl": "reinforcement learning",
    "gan": "generative adversarial network",
    "vae": "variational autoencoder",
}

# ─── Phase 6: Cognitive Optimization ──────────────────────────
COGNITIVE_DIR = os.path.join(DATA_DIR, "cognitive")
os.makedirs(COGNITIVE_DIR, exist_ok=True)

MEMORY_EVOLUTION_ENABLED = True
FAILURE_TRACKING_ENABLED = True
STRATEGY_LEARNING_ENABLED = True
KNOWLEDGE_GRAPH_ENABLED = True
AUTO_OPTIMIZATION_INTERVAL = 50     # run optimization every N queries

# ─── Phase 7: Voice Agent ─────────────────────────────────
VOICE_ENABLED = True
WHISPER_MODEL = "base"               # tiny, base, small, medium, large
VOICE_LANGUAGE = "en"
VOICE_SILENCE_THRESHOLD = 500        # energy threshold for VAD
VOICE_RECORD_SECONDS = 5             # max recording per utterance
VOICE_TTS_RATE = 175                 # speech rate (words per minute)
VOICE_TTS_VOLUME = 0.9               # TTS volume (0.0–1.0)
VOICE_MODE = "push_to_talk"          # push_to_talk, continuous, wake_word
VOICE_WAKE_WORD = "hey agent"

# Phase 7: Desktop UI
UI_THEME = "dark"
UI_WINDOW_SIZE = "1200x800"

# ─── Phase 8: Desktop Automation ──────────────────────────
DESKTOP_ENABLED = True
DESKTOP_SAFE_MODE = True         # require confirmation for destructive ops
ALLOWED_DIRS = [os.path.expanduser("~")]  # file ops allowed directories
APP_REGISTRY_FILE = os.path.join(DATA_DIR, "app_registry.json")
SCREENSHOTS_DIR = os.path.join(DATA_DIR, "screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# Phase 8: Email
EMAIL_ENABLED = False            # disabled until credentials set
EMAIL_IMAP_SERVER = os.getenv("AGENT_IMAP_SERVER", "imap.gmail.com")
EMAIL_SMTP_SERVER = os.getenv("AGENT_SMTP_SERVER", "smtp.gmail.com")
EMAIL_SMTP_PORT = int(os.getenv("AGENT_SMTP_PORT", "587"))
EMAIL_ADDRESS = os.getenv("AGENT_EMAIL", "")
EMAIL_PASSWORD = os.getenv("AGENT_EMAIL_PASSWORD", "")

# Phase 8: Telegram Bot
TELEGRAM_ENABLED = False         # disabled until token set
TELEGRAM_BOT_TOKEN = os.getenv("AGENT_TELEGRAM_TOKEN", "")
TELEGRAM_ALLOWED_USERS = []      # whitelist of Telegram user IDs
TELEGRAM_SEND_STARTUP = True

# ─── Logging Settings ──────────────────────────────────────────────
LOG_FILE = os.path.join(LOG_DIR, "agent.log")
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s"
LOG_LEVEL = "DEBUG"

