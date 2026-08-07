"""
Theme — Dark theme constants and styling for the desktop UI.

Matches the existing Rich CLI branding (purple/cyan accents)
with a modern glassmorphism-inspired dark design.
"""

# ─── Color Palette ──────────────────────────────────────────────

# Backgrounds
BG_PRIMARY = "#0f0f1a"          # Deep navy black
BG_SECONDARY = "#1a1a2e"        # Dark navy
BG_TERTIARY = "#16213e"         # Slightly lighter navy
BG_CARD = "#1e2a45"             # Card background
BG_HOVER = "#253555"            # Hover state
BG_INPUT = "#0d1b2a"            # Input field background

# Accents
BRAND = "#a855f7"               # Purple (primary brand)
BRAND_DARK = "#7c3aed"          # Deeper purple
BRAND_LIGHT = "#c084fc"         # Lighter purple
ACCENT = "#06b6d4"              # Cyan
ACCENT_DARK = "#0891b2"         # Deeper cyan
ACCENT_LIGHT = "#22d3ee"        # Lighter cyan

# Semantic colors
SUCCESS = "#22c55e"             # Green
SUCCESS_DARK = "#16a34a"
WARN = "#f59e0b"                # Amber
WARN_DARK = "#d97706"
ERROR = "#ef4444"               # Red
ERROR_DARK = "#dc2626"

# Text
TEXT_PRIMARY = "#f8fafc"         # Almost white
TEXT_SECONDARY = "#94a3b8"      # Slate gray
TEXT_DIM = "#64748b"            # Dimmer slate
TEXT_MUTED = "#475569"          # Very dim

# Borders
BORDER_DEFAULT = "#334155"      # Subtle border
BORDER_ACTIVE = "#a855f7"       # Active/focused border

# ─── Typography ─────────────────────────────────────────────────

FONT_FAMILY = "Segoe UI"        # Windows default (fallback: Helvetica)
FONT_MONO = "Consolas"          # Monospace font

FONT_SIZE_XL = 18
FONT_SIZE_LG = 14
FONT_SIZE_MD = 12
FONT_SIZE_SM = 10
FONT_SIZE_XS = 9

# ─── Spacing ────────────────────────────────────────────────────

PAD_XL = 24
PAD_LG = 16
PAD_MD = 12
PAD_SM = 8
PAD_XS = 4

# ─── Dimensions ─────────────────────────────────────────────────

SIDEBAR_WIDTH = 220
WINDOW_MIN_WIDTH = 1000
WINDOW_MIN_HEIGHT = 650
CORNER_RADIUS = 12
BUTTON_RADIUS = 8
INPUT_HEIGHT = 40
CARD_PADDING = 16

# ─── Status Colors ──────────────────────────────────────────────

STATUS_COLORS = {
    "idle": TEXT_DIM,
    "listening": ACCENT,
    "transcribing": BRAND,
    "processing": WARN,
    "speaking": SUCCESS,
    "paused": TEXT_MUTED,
    "stopped": ERROR,
    "healthy": SUCCESS,
    "active": SUCCESS,
    "learning": ACCENT,
    "warning": WARN,
    "critical": ERROR,
    "empty": TEXT_DIM,
}

# ─── Emojis / Icons ────────────────────────────────────────────

ICONS = {
    "mic": "🎤",
    "mic_off": "🔇",
    "send": "📤",
    "brain": "🧠",
    "chart": "📊",
    "settings": "⚙️",
    "home": "🏠",
    "memory": "💾",
    "agent": "🤖",
    "workflow": "🎯",
    "model": "🔮",
    "search": "🔍",
    "success": "✅",
    "warning": "⚠️",
    "error": "❌",
    "info": "ℹ️",
    "speaker": "🔊",
    "thinking": "💭",
    "rocket": "🚀",
    "graph": "🕸️",
    "tools": "🔧",
}
