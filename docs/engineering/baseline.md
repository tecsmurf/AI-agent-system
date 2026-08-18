# Engineering Baseline — Frozen Snapshot

> Captured: 2026-08-18  
> Commit: `ead38f9` (Phase 8 complete)  
> Branch: `main`

---

## Codebase Metrics

| Metric | Value |
|--------|-------|
| **Total lines** | 21,584 |
| **Code lines** (non-blank, non-comment) | 17,196 |
| **Blank lines** | 3,658 |
| **Comment lines** | 730 |
| **Python source files** | 127 |
| **Classes** | 228 |
| **Functions** | 1,194 |
| **Test functions** | 286 |
| **Dependencies** | 17 packages (in `requirements.txt`) |
| **`pyproject.toml`** | Does not exist |
| **Entrypoints** | `app/main.py` (CLI), `app/ui/app.py` (Desktop UI) |

---

## Test Results

```
280 passed, 5 skipped, 1 failed (2.52s)
```

### Known Failures

| Test | File | Issue |
|------|------|-------|
| `TestMemoryCompressor::test_apply_decay` | `tests/test_phase3_memory.py:183` | Linear decay clamps both values to `0.05`, losing relative ordering. `assert 0.05 < 0.05` fails. |

### Skipped Tests (5)

All in `tests/test_phase8_desktop.py` — require `psutil` installed:
- `TestSystemMonitor::test_cpu_usage`
- `TestSystemMonitor::test_memory_usage`
- `TestSystemMonitor::test_disk_usage`
- `TestSystemMonitor::test_battery`
- `TestSystemMonitor::test_full_report`

---

## Module Breakdown

| Module | Files | Lines | Key Responsibility |
|--------|-------|-------|--------------------|
| `cognitive/` | 8 | 1,996 | Meta-agent, failure analysis, knowledge graph, strategy optimizer, reflection analytics, autonomous reflection, memory evolution |
| `voice/` | 6 | 1,969 | Whisper STT, pyttsx3 TTS, VoiceCommander (70+ intents), VoiceAgent pipeline, MicrophoneListener |
| `desktop/` | 9 | 1,935 | Mouse/keyboard automation, window management, app launcher (17+ apps), email, files, screenshot, sysinfo, clipboard |
| root (`app/`) | 5 | 1,912 | `main.py` (1,119), `agent.py` (528), `config.py`, `provider.py`, `__init__.py` |
| `memory/` | 11 | 1,858 | Embeddings, vectorstore, retrieval, compression, context, schemas, gdrive sync, advanced facade |
| `core/` | 15 | 1,570 | Tool registry, state machine (11 states), events, metrics, personas, sessions, preprocessor, validator, prompts, retry, task queue, knowledge, executor |
| `model_orchestration/` | 6 | 1,397 | Model orchestrator, auto-discovery, capability scoring, hardware analyzer, fallback router |
| `workflow/` | 7 | 1,140 | Workflow engine, autonomous executor, recursive planner, checkpoint/resume, monitor, models |
| `ui/` | 4 | 936 | CustomTkinter desktop app, 7 custom widgets, dark theme |
| `models/` | 9 | 782 | Ollama, OpenAI, Groq, Anthropic, HuggingFace providers, model manager, base |
| `agents/` | 8 | 768 | Coordinator, researcher, coder, critic, analyst, protocols, base |
| `telegram/` | 3 | 485 | Bot (15+ commands), voice handler (OGG→WAV→Whisper) |
| `browser/` | 3 | 466 | BrowserAgent (Playwright/requests fallback), actions |
| `reasoning/` | 5 | 463 | LLM decision engine, reflection, planner, policy presets |
| `executive/` | 2 | 275 | Executive orchestrator (intent routing) |
| `tools/` | 5 | 235 | Wikipedia search, LLM answer, summarize, calculator |
| `plugins/` | 3 | 147 | Plugin loader, example plugin |
| `observability/` | 2 | 100 | Structured logger |
| `streaming/` | 2 | 90 | StreamingHandler |

### Tests Breakdown

| File | Lines | Test Functions |
|------|-------|----------------|
| `test_phase6_cognitive.py` | 624 | 62 |
| `test_phase8_desktop.py` | 429 | 46 |
| `test_phase7_voice.py` | 376 | 40 |
| `test_model_orchestration.py` | 356 | 36 |
| `test_phase5_workflow.py` | 347 | 30 |
| `test_phase3_memory.py` | 201 | 18 |
| `test_new_systems.py` | 167 | 19 |
| `test_phase4_agents.py` | 152 | 16 |
| `test_phase8_telegram.py` | 94 | 12 |
| `test_registry.py` | 84 | 7 |
| `test_preprocessor.py` | 80 | 10 |
| `test_memory.py` | 107 | 6 |
| `test_calculator.py` | 42 | 4 |

---

## Top 10 Largest Files

| File | Lines |
|------|-------|
| `app/main.py` | 1,119 |
| `app/voice/commander.py` | 1,060 |
| `tests/test_phase6_cognitive.py` | 624 |
| `app/agent.py` | 528 |
| `app/ui/app.py` | 485 |
| `tests/test_phase8_desktop.py` | 429 |
| `app/cognitive/knowledge_graph.py` | 398 |
| `app/browser/agent.py` | 380 |
| `tests/test_phase7_voice.py` | 376 |
| `app/model_orchestration/orchestrator.py` | 374 |

---

## Dependencies (requirements.txt)

| Package | Version | Category |
|---------|---------|----------|
| requests | ≥2.31.0 | Core |
| ollama | ≥0.4.0 | Core |
| pydantic | ≥2.0.0 | Core |
| rich | ≥13.0.0 | UI (Terminal) |
| pytest | ≥8.0.0 | Testing |
| python-dateutil | ≥2.8.0 | Utilities |
| openai-whisper | ≥20231117 | Voice STT |
| pyttsx3 | ≥2.90 | Voice TTS |
| sounddevice | ≥0.4.6 | Voice Audio |
| numpy | ≥1.24.0 | Voice/Math |
| scipy | ≥1.11.0 | Voice/Math |
| customtkinter | ≥5.2.0 | Desktop UI |
| pyautogui | ≥0.9.54 | Desktop Automation |
| pygetwindow | ≥0.0.9 | Window Management |
| psutil | ≥5.9.0 | System Monitoring |
| pyperclip | ≥1.8.0 | Clipboard |
| Pillow | ≥10.0.0 | Screenshots |
| python-telegram-bot | ≥21.0 | Telegram Bot |
| pydub | ≥0.25.0 | Audio Conversion |

---

## Environment Variables

| Variable | Module | Purpose |
|----------|--------|---------|
| `AGENT_EMAIL` | `app/config.py` | Email address for IMAP/SMTP |
| `AGENT_EMAIL_PASSWORD` | `app/config.py` | Email app password |
| `AGENT_IMAP_SERVER` | `app/config.py` | IMAP server host |
| `AGENT_SMTP_SERVER` | `app/config.py` | SMTP server host |
| `AGENT_TELEGRAM_TOKEN` | `app/config.py` | Telegram bot token |
| `OPENAI_API_KEY` | `app/models/openai_model.py` | OpenAI API key |
| `GROQ_API_KEY` | `app/models/groq_model.py` | Groq API key |
| `ANTHROPIC_API_KEY` | `app/models/anthropic_model.py` | Anthropic API key |
| `HF_API_TOKEN` | `app/models/huggingface_model.py` | HuggingFace API token |

---

## CLI Commands (from help menu)

```
exit / quit                Exit the agent
tools                     Show registered tools
memory                    Show recent memory entries
session                   Show session info
persona <name>            Switch persona
personas                  List available personas
model <provider> <name>   Switch model
providers                 List registered model providers
recall <query>            Semantic search across past memories
knowledge                 Show semantic memory stats
agents                    List specialist agents
delegate <query>          Route query to best specialist agent
team <query>              Run multiple agents + merge results
goal <description>        Start autonomous workflow execution
browse <url>              Navigate browser agent to a URL
workflows                 List completed workflows & checkpoints
resume <id>               Resume a paused/crashed workflow
executive                 Show executive orchestrator stats
models                    Show discovered models & capabilities
model-assign              Show agent-to-model assignments
metrics                   Show performance metrics
graph                     Show last execution graph
prompts                   List prompt templates
cognitive                 Show cognitive health dashboard
optimize                  Run cognitive optimization cycle
failures                  Show failure analysis summary
graph-k                   Show knowledge graph stats
strategies                Show learned strategy performance
cognitive-report          Full cognitive optimization report
ui                        Launch desktop UI with voice control
voice                     Enable voice mode in terminal
screenshot                Take a screenshot
sysinfo                   Show system info (CPU, RAM, battery, disk)
launch <app>              Launch an application
desktop                   Show desktop automation status
telegram                  Start Telegram bot
clear                     Clear the screen
help                      Show this help
```

---

## Known Security Risks

1. **No input sanitization** on tool outputs injected into LLM prompts
2. **No URL validation** in browser agent
3. **No permission system** for desktop automation (mouse/keyboard)
4. **Secrets in plain text** via environment variables (no masking in logs)
5. **No prompt injection defense** for web-scraped content
6. **Broad `except Exception`** patterns throughout codebase (~50+ instances)
7. **No rate limiting** on LLM API calls
8. **File operations** safety depends only on path whitelist (no sandbox)

---

## Platform-Specific Code

| Component | Platform | Library |
|-----------|----------|---------|
| Desktop automation | Windows | `pyautogui` |
| Window management | Windows | `pygetwindow` |
| App launcher | Windows | Hard-coded Windows paths |
| System monitoring | Cross-platform | `psutil` |
| Clipboard | Cross-platform | `pyperclip` |
| TTS | Cross-platform | `pyttsx3` |
| STT | Cross-platform | `openai-whisper` |
