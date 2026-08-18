# Phase 8 — Desktop Automation & Telegram Bot

## Overview

Phase 8 extends the AI Agent System with full desktop control and remote access via Telegram. The Voice Agent (Phase 7) can now command your computer — launch apps, manage windows, take screenshots, check emails, organize files, monitor system resources, and accept remote commands through Telegram.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│           Voice Agent / CLI / Desktop UI              │
│                  (User Interface)                      │
├─────────────────────────────────────────────────────┤
│              VoiceCommander (70+ intents)              │
│     System │ Agent │ Cognitive │ Desktop │ Telegram    │
├──────┬──────┬──────┬──────┬──────┬──────┬───────────┤
│Launch│Window│File  │Screen│System│Email │ Clipboard  │
│ App  │ Mgr  │ Ops  │ Cap  │ Mon  │Agent │ Manager    │
├──────┴──────┴──────┴──────┴──────┴──────┴───────────┤
│                  Desktop Layer                         │
│  pyautogui │ pygetwindow │ psutil │ pyperclip │ IMAP  │
├─────────────────────────────────────────────────────┤
│               Telegram Bot Layer                       │
│  python-telegram-bot │ Voice Handler │ Auth Whitelist  │
└─────────────────────────────────────────────────────┘
```

## Modules

### Desktop Package (`app/desktop/`)

| Module | Class | Lines | Responsibility |
|--------|-------|-------|----------------|
| `automation.py` | `DesktopAutomation` | ~190 | Mouse/keyboard control with bounds checking and failsafe |
| `windows.py` | `WindowManager` | ~230 | Window focus, minimize, maximize, close, resize, fuzzy title match |
| `launcher.py` | `AppLauncher` | ~270 | Launch apps by name (17+ built-in), custom registration, kill apps |
| `email_agent.py` | `EmailAgent` | ~250 | IMAP inbox fetch, read, search; SMTP send; env var credentials |
| `file_ops.py` | `FileOperations` | ~280 | List, search, move, copy, delete, read, organize-by-type; path safety |
| `screenshot.py` | `ScreenCapture` | ~180 | Full/region/window screenshots, pixel color, screen description |
| `system_info.py` | `SystemMonitor` | ~190 | CPU, RAM, disk, battery, network, processes, system overview |
| `clipboard.py` | `ClipboardManager` | ~100 | Get/set clipboard, history ring buffer |

### Telegram Package (`app/telegram/`)

| Module | Class | Lines | Responsibility |
|--------|-------|-------|----------------|
| `bot.py` | `AgentTelegramBot` | ~280 | Bot core, 15+ command handlers, user whitelist, rate limiting |
| `voice_handler.py` | `TelegramVoiceHandler` | ~130 | OGG→WAV conversion, Whisper transcription, command routing |

## Voice Commands (30+ new)

### App Control
| Command | Example |
|---------|---------|
| `open <app>` | "open chrome", "launch vscode", "start notepad" |
| `kill app <app>` | "kill app chrome", "close app notepad" |

### Window Management
| Command | Example |
|---------|---------|
| `list windows` | "show windows", "open windows" |
| `focus <title>` | "focus chrome", "switch to vscode" |
| `minimize <title>` | "minimize notepad" |
| `maximize <title>` | "maximize chrome" |
| `close window <title>` | "close window notepad" |

### File Operations
| Command | Example |
|---------|---------|
| `list files <path>` | "ls C:\Users", "dir Documents" |
| `search files <pattern>` | "find files *.py" |
| `organize <dir>` | "organize Downloads" |
| `read file <path>` | "cat readme.md" |

### System Monitoring
| Command | Example |
|---------|---------|
| `battery` | "battery", "power", "charge" |
| `cpu` | "cpu", "processor" |
| `ram` | "ram", "memory usage" |
| `disk` | "disk space", "storage" |
| `system info` | "system status", "sysinfo" |
| `processes` | "what's running", "top" |
| `network` | "ip address", "internet" |

### Email
| Command | Example |
|---------|---------|
| `check email` | "inbox", "mail" |
| `unread` | "how many emails", "unread emails" |

### Other
| Command | Example |
|---------|---------|
| `screenshot` | "take screenshot", "screen capture" |
| `clipboard` | "what's copied", "show clipboard" |
| `copy to clipboard <text>` | "copy to clipboard hello world" |

## Telegram Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message |
| `/help` | List all commands |
| `/ask <query>` | Ask the agent anything |
| `/delegate <query>` | Route to specialist agent |
| `/team <query>` | Multi-agent parallel |
| `/goal <desc>` | Start autonomous workflow |
| `/cognitive` | Health dashboard |
| `/screenshot` | Take & send screenshot |
| `/system` | System info |
| `/launch <app>` | Launch application |
| `/files <path>` | List directory |
| `/email` | Check inbox |
| `/clipboard` | Get clipboard |
| `/metrics` | Performance stats |
| `/status` | Bot status |
| Voice messages | Auto-transcribed with Whisper |

## Configuration

### Environment Variables

```bash
# Email (optional)
AGENT_EMAIL=your@email.com
AGENT_EMAIL_PASSWORD=your-app-password
AGENT_IMAP_SERVER=imap.gmail.com
AGENT_SMTP_SERVER=smtp.gmail.com

# Telegram (optional)
AGENT_TELEGRAM_TOKEN=your-bot-token-from-botfather
```

### Config Constants (`app/config.py`)

| Setting | Default | Description |
|---------|---------|-------------|
| `DESKTOP_ENABLED` | `True` | Enable desktop automation |
| `DESKTOP_SAFE_MODE` | `True` | Confirm destructive operations |
| `ALLOWED_DIRS` | `[~/]` | File operations allowed paths |
| `EMAIL_ENABLED` | `False` | Enable email (needs env vars) |
| `TELEGRAM_ENABLED` | `False` | Enable Telegram (needs token) |
| `TELEGRAM_ALLOWED_USERS` | `[]` | Whitelist of Telegram user IDs |

## Safety Features

1. **pyautogui FAILSAFE**: Move mouse to top-left corner to abort any automation
2. **Path whitelisting**: File operations restricted to allowed directories
3. **Telegram auth**: Only whitelisted user IDs can send commands
4. **Bounds checking**: Mouse coordinates validated against screen size
5. **Action logging**: All desktop actions are logged for audit

## Dependencies

```bash
# Desktop automation
pip install pyautogui pygetwindow psutil pyperclip Pillow

# Telegram bot
pip install python-telegram-bot

# Voice messages (Telegram)
pip install pydub  # or install ffmpeg
```

## Tests

```bash
# Phase 8 only
python -m pytest tests/test_phase8_desktop.py tests/test_phase8_telegram.py -v

# Full suite
python -m pytest tests/ -v
```

**Test counts**: 58 passed, 5 skipped (psutil-dependent tests skip without psutil)
