"""
AI Agent System — Interactive CLI with Rich UI.

A beautiful terminal interface for the autonomous agent framework.
Features colored panels, spinners, tables, reasoning graphs, and
persona switching.
"""

from __future__ import annotations

import logging
import sys
import os

# ── Fix imports: add project root to path ────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich import box

from app.config import (
    CONFIDENCE_THRESHOLD, LLM_MODEL, LLM_PROVIDER, LEGACY_MEMORY_PATH,
    DEFAULT_PERSONA, DEFAULT_REASONING_POLICY, MEMORY_AUTO_INDEX,
    EMBEDDING_PROVIDER, VECTOR_STORE_BACKEND,
)
from app.core.registry import ToolRegistry, Tool
from app.core.session import SessionManager
from app.core.events import EventBus, ToolExecutedEvent, MemoryStoredEvent
from app.core.state_machine import AgentStateMachine
from app.core.metrics import MetricsCollector
from app.core.personas import PersonaManager
from app.core.graph import ExecutionGraph
from app.core.prompts import PromptManager
from app.memory.store import StructuredMemory
from app.memory.advanced import MemorySystem
from app.memory.processor import MemoryProcessor
from app.memory.embeddings import EmbeddingEngine
from app.memory.vectorstore import create_vector_store
from app.memory.retrieval import SemanticRetriever
from app.memory.gdrive import MemorySyncManager
from app.observability.logger import setup_logging
from app.plugins.loader import PluginManager
from app.agent import Agent
from app.provider import get_model_manager, switch_model, add_provider
from app.agents.coordinator import AgentCoordinator
from app.workflow.engine import WorkflowEngine
from app.browser.agent import BrowserAgent
from app.executive.orchestrator import ExecutiveOrchestrator
from app.model_orchestration.orchestrator import ModelOrchestrator

# Phase 6: Cognitive Optimization
from app.cognitive.memory_evolution import MemoryEvolution
from app.cognitive.failure_analysis import FailureAnalyzer
from app.cognitive.strategy_optimizer import StrategyOptimizer
from app.cognitive.knowledge_graph import KnowledgeGraph
from app.cognitive.reflection_analytics import ReflectionAnalytics
from app.cognitive.autonomous_reflection import AutonomousReflector
from app.cognitive.meta_agent import MetaLearningAgent

# ── Tool functions ───────────────────────────────────────────────
from app.tools.search import wikipedia_search
from app.tools.summarize import summarize_text
from app.tools.answer import llm_answer
from app.tools.calculator import calculate

# ─── Constants ──────────────────────────────────────────────────
BRAND = "#a855f7"
ACCENT = "#06b6d4"
SUCCESS = "#22c55e"
WARN = "#f59e0b"
ERROR = "#ef4444"
DIM = "#6b7280"
THINK = "#8b5cf6"

# ── Fix Windows encoding for Unicode box-drawing characters ──
if sys.platform == "win32":
    os.system("chcp 65001 > nul 2>&1")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

console = Console(force_terminal=True)
logger = logging.getLogger("agent.main")


# ─── Banner ─────────────────────────────────────────────────────

def show_banner():
    banner = """
 █████╗  ██████╗ ███████╗███╗   ██╗████████╗
██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝
███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║   
██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║   
██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║   
╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝   
    """
    console.print(Panel(
        Text(banner, style=f"bold {BRAND}", justify="center"),
        title="[bold white]Autonomous Modular AI Agent Framework[/]",
        subtitle=f"[{DIM}]v3.0 • {LLM_PROVIDER}/{LLM_MODEL}[/]",
        border_style=BRAND, box=box.DOUBLE_EDGE, padding=(0, 2),
    ))


def show_session_info(session_id, memory_count, tool_count, persona_name, policy_name):
    t = Table(show_header=False, box=None, padding=(0, 2))
    t.add_column("Key", style=f"bold {ACCENT}")
    t.add_column("Value", style="white")
    t.add_row("Session", session_id)
    t.add_row("Memory", str(memory_count))
    t.add_row("Tools", str(tool_count))
    t.add_row("Model", f"{LLM_PROVIDER}/{LLM_MODEL}")
    t.add_row("Persona", persona_name)
    t.add_row("Policy", policy_name)
    console.print(Panel(t, title=f"[bold {ACCENT}]Session[/]", border_style=ACCENT, box=box.ROUNDED))


def show_tools(registry):
    t = Table(title="Tools", box=box.SIMPLE_HEAVY, title_style=f"bold {BRAND}",
              header_style=f"bold {ACCENT}", border_style=DIM)
    t.add_column("#", style="dim", width=3)
    t.add_column("Tool", style=f"bold {BRAND}")
    t.add_column("Category", style=ACCENT)
    t.add_column("Safety", width=8)
    t.add_column("Description", style="white")
    for i, m in enumerate(registry.list_tools(), 1):
        safety = f"[{ERROR}]⚠[/]" if m.dangerous else f"[{SUCCESS}]✓[/]"
        if m.requires_confirmation:
            safety += f" [{WARN}]🔒[/]"
        t.add_row(str(i), m.name, m.category, safety, m.description)
    console.print(t)


def show_help():
    h = f"""
[bold]Commands:[/]

  [{ACCENT}]exit[/] / [{ACCENT}]quit[/]                Exit the agent
  [{ACCENT}]tools[/]                     Show registered tools
  [{ACCENT}]memory[/]                    Show recent memory entries
  [{ACCENT}]session[/]                   Show session info
  [{ACCENT}]persona <name>[/]            Switch persona (default/research/coder/analyst/concise)
  [{ACCENT}]personas[/]                  List available personas
  [{ACCENT}]model <provider> <name>[/]   Switch model (e.g. model ollama llama3)
  [{ACCENT}]providers[/]                 List registered model providers
  [{ACCENT}]recall <query>[/]            Semantic search across past memories
  [{ACCENT}]knowledge[/]                 Show semantic memory stats
  [{ACCENT}]agents[/]                    List specialist agents
  [{ACCENT}]delegate <query>[/]          Route query to best specialist agent
  [{ACCENT}]team <query>[/]              Run multiple agents + merge results
  [{ACCENT}]goal <description>[/]        Start autonomous workflow execution
  [{ACCENT}]browse <url>[/]              Navigate browser agent to a URL
  [{ACCENT}]workflows[/]                 List completed workflows & checkpoints
  [{ACCENT}]resume <id>[/]               Resume a paused/crashed workflow
  [{ACCENT}]executive[/]                 Show executive orchestrator stats
  [{ACCENT}]models[/]                    Show discovered models & capabilities
  [{ACCENT}]model-assign[/]              Show agent-to-model assignments
  [{ACCENT}]metrics[/]                   Show performance metrics
  [{ACCENT}]graph[/]                     Show last execution graph
  [{ACCENT}]prompts[/]                   List prompt templates
  [{ACCENT}]cognitive[/]                 Show cognitive health dashboard
  [{ACCENT}]optimize[/]                  Run cognitive optimization cycle
  [{ACCENT}]failures[/]                  Show failure analysis summary
  [{ACCENT}]graph-k[/]                   Show knowledge graph stats
  [{ACCENT}]strategies[/]                Show learned strategy performance
  [{ACCENT}]cognitive-report[/]           Full cognitive optimization report
  [{ACCENT}]ui[/]                        Launch desktop UI with voice control
  [{ACCENT}]voice[/]                     Enable voice mode in terminal
  [{ACCENT}]screenshot[/]                Take a screenshot
  [{ACCENT}]sysinfo[/]                   Show system info (CPU, RAM, battery, disk)
  [{ACCENT}]launch \u003capp\u003e[/]              Launch an application
  [{ACCENT}]desktop[/]                   Show desktop automation status
  [{ACCENT}]telegram[/]                  Start Telegram bot
  [{ACCENT}]clear[/]                     Clear the screen
  [{ACCENT}]help[/]                      Show this help

[bold]Tips:[/]
  • Ask questions naturally — the agent decides which tool to use
  • Try: [italic]"delegate What is machine learning?"[/] to use specialist agents
  • Try: [italic]"team compare Python vs Java"[/] for multi-agent response
  • Try: [italic]"goal Research AI trends and create a report"[/] for autonomous execution
  • Try: [italic]"browse https://python.org"[/] to scrape a webpage
  • Try: [italic]"recall machine learning"[/] to search past memories
  • Try: [italic]"cognitive"[/] to see the AI's self-improvement status
"""
    console.print(Panel(h, title=f"[bold {BRAND}]Help[/]", border_style=BRAND, box=box.ROUNDED))


def show_memory(memory):
    entries = memory.retrieve_latest(10)
    if not entries:
        console.print(f"  [{DIM}]No memory entries yet.[/]")
        return
    t = Table(title="Recent Memory", box=box.SIMPLE_HEAVY, title_style=f"bold {BRAND}",
              header_style=f"bold {ACCENT}", border_style=DIM)
    t.add_column("#", style="dim", width=3)
    t.add_column("Query", style="white", max_width=30)
    t.add_column("Tool", style=ACCENT, width=10)
    t.add_column("Conf", width=8)
    t.add_column("Response", style="white", max_width=40)
    for i, e in enumerate(entries, 1):
        c = e.confidence
        cs = SUCCESS if c >= 0.7 else (WARN if c >= 0.4 else ERROR)
        t.add_row(str(i), e.query[:30], e.tool_used, f"[{cs}]{c:.0%}[/]", e.response[:40] + "...")
    console.print(t)


def show_metrics(metrics):
    s = metrics.get_summary()
    t = Table(title="Performance Metrics", box=box.SIMPLE_HEAVY,
              title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
    t.add_column("Metric", style=f"bold {ACCENT}")
    t.add_column("Value", style="white")
    t.add_row("Total Queries", str(s["total_queries"]))
    t.add_row("Total Tokens", str(s["total_tokens"]))
    t.add_row("Tool Executions", str(s["total_tool_executions"]))
    t.add_row("Tool Failures", str(s["tool_failures"]))
    for comp, avg in s.get("avg_latency", {}).items():
        t.add_row(f"Avg Latency ({comp})", f"{avg:.0f}ms")
    console.print(t)


def show_personas(persona_mgr):
    t = Table(title="Agent Personas", box=box.SIMPLE_HEAVY,
              title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
    t.add_column("Name", style=f"bold {BRAND}")
    t.add_column("Active", width=6)
    t.add_column("Depth", width=5)
    t.add_column("Tools", style=ACCENT)
    t.add_column("Description", style="white")
    for p in persona_mgr.list_personas():
        active = f"[{SUCCESS}]✓[/]" if p["active"] else ""
        t.add_row(p["name"], active, str(p["depth"]), ", ".join(p["tools"]) or "all", p["description"])
    console.print(t)


# ─── Callbacks ──────────────────────────────────────────────────

def on_thinking(msg): console.print(f"  [{THINK}]⟡ {msg}[/]")

def on_tool_selected(tool, conf):
    cs = SUCCESS if conf >= 0.7 else (WARN if conf >= 0.4 else ERROR)
    bar = "█" * int(conf * 20) + "░" * (20 - int(conf * 20))
    console.print(f"  [{ACCENT}]⚙ Tool:[/] [bold]{tool}[/]  [{cs}]{bar} {conf:.0%}[/]")

def on_tool_result(tool, result):
    p = result[:120].replace("\n", " ")
    if len(result) > 120: p += "..."
    console.print(f"  [{DIM}]↳ {p}[/]")

def on_reflection(r):
    icon = "✓" if r.get("is_useful") else "✗"
    s = SUCCESS if r.get("is_useful") else WARN
    console.print(f"  [{s}]{icon} Reflection:[/] quality={r.get('quality_score', 0):.0%}, action={r.get('suggested_action', 'accept')}")

def on_plan(subtasks):
    console.print(f"\n  [bold {BRAND}]📋 Execution Plan[/]")
    for t in subtasks:
        console.print(f"    [{ACCENT}]Step {t['step']}:[/] {t['action']}({t['query'][:50]}...)")
    console.print()


# ─── Main ───────────────────────────────────────────────────────

def build_agent():
    setup_logging()

    # Event bus
    event_bus = EventBus()

    # Metrics
    metrics = MetricsCollector()

    # Persona
    persona_mgr = PersonaManager()
    persona_mgr.set_persona(DEFAULT_PERSONA)

    # Registry
    registry = ToolRegistry()
    registry.register(Tool("search", wikipedia_search, "Search information from Wikipedia", "search"))
    registry.register(Tool("summarize", summarize_text, "Summarize given text concisely", "reasoning"))
    registry.register(Tool("answer", llm_answer, "Answer questions using LLM reasoning", "reasoning"))
    registry.register(Tool("calculate", calculate, "Evaluate mathematical expressions safely", "utility"))

    # Load plugins
    plugin_mgr = PluginManager()
    loaded = plugin_mgr.load_all(registry)
    if loaded > 0:
        console.print(f"  [{SUCCESS}]✓ Loaded {loaded} plugins[/]")

    # Memory
    memory = StructuredMemory()
    if os.path.exists(LEGACY_MEMORY_PATH):
        migrated = memory.migrate_legacy(LEGACY_MEMORY_PATH)
        if migrated > 0:
            console.print(f"  [{SUCCESS}]✓ Migrated {migrated} entries from legacy memory[/]")

    # Advanced memory
    memory_system = MemorySystem(memory)

    # Phase 3: Persistent memory systems
    mem_processor = MemoryProcessor()
    embedding_engine = EmbeddingEngine(preferred_provider=EMBEDDING_PROVIDER)
    vector_store = create_vector_store(VECTOR_STORE_BACKEND)
    retriever = SemanticRetriever(
        embedding_engine=embedding_engine,
        vector_store=vector_store,
    )
    sync_mgr = MemorySyncManager()

    console.print(f"  [{SUCCESS}]✓ Semantic memory: {embedding_engine.provider_name} embeddings, {vector_store.__class__.__name__}[/]")

    # Prompt manager
    prompt_mgr = PromptManager()

    # State machine
    state_machine = AgentStateMachine(event_bus=event_bus)

    # Execution graph
    graph = ExecutionGraph(console)

    # Session
    session = SessionManager()
    session.create_session()

    # Agent created below after Phase 6 cognitive subsystems are initialized

    # Phase 4: Multi-Agent Coordinator
    coordinator = AgentCoordinator(registry=registry, event_bus=event_bus)
    console.print(f"  [{SUCCESS}]✓ Multi-agent: {len(coordinator.list_agents())} specialists ready[/]")

    # Phase 5: Executive Orchestrator + Workflow Engine + Browser
    executive = ExecutiveOrchestrator(registry=registry, coordinator=coordinator, event_bus=event_bus)
    console.print(f"  [{SUCCESS}]✓ Executive orchestrator: workflow engine + browser agent ready[/]")

    # Model Orchestration: auto-discover + capability analysis
    model_orch = ModelOrchestrator()
    try:
        orch_summary = model_orch.initialize()
        local_n = orch_summary.get("local_models", 0)
        cloud_n = orch_summary.get("cloud_models", 0)
        console.print(f"  [{SUCCESS}]✓ Model orchestrator: {local_n} local + {cloud_n} cloud models discovered[/]")
    except Exception as e:
        console.print(f"  [{WARN}]⚠ Model orchestrator: {e}[/]")

    # Phase 6: Cognitive Optimization subsystems
    mem_evolution = MemoryEvolution()
    failure_analyzer = FailureAnalyzer()
    strategy_optimizer = StrategyOptimizer()
    knowledge_graph = KnowledgeGraph()
    reflection_analytics = ReflectionAnalytics()
    autonomous_reflector = AutonomousReflector(
        failure_analyzer=failure_analyzer,
        strategy_optimizer=strategy_optimizer,
        reflection_analytics=reflection_analytics,
    )
    meta_agent = MetaLearningAgent(
        memory_evolution=mem_evolution,
        failure_analyzer=failure_analyzer,
        strategy_optimizer=strategy_optimizer,
        knowledge_graph=knowledge_graph,
        reflection_analytics=reflection_analytics,
        autonomous_reflector=autonomous_reflector,
    )
    console.print(f"  [{SUCCESS}]✓ Cognitive optimization: 6 subsystems active[/]")

    # Wire cognitive hooks into agent
    agent = Agent(
        registry=registry, memory=memory, session=session,
        failure_analyzer=failure_analyzer,
        strategy_optimizer=strategy_optimizer,
        reflection_analytics=reflection_analytics,
        knowledge_graph=knowledge_graph,
        memory_evolution=mem_evolution,
        meta_agent=meta_agent,
    )

    return {
        "agent": agent, "registry": registry, "memory": memory,
        "session": session, "event_bus": event_bus, "metrics": metrics,
        "persona_mgr": persona_mgr, "graph": graph, "prompt_mgr": prompt_mgr,
        "state_machine": state_machine, "memory_system": memory_system,
        "plugin_mgr": plugin_mgr,
        "mem_processor": mem_processor, "retriever": retriever,
        "sync_mgr": sync_mgr, "embedding_engine": embedding_engine,
        "coordinator": coordinator,
        "executive": executive,
        "model_orch": model_orch,
        # Phase 6
        "mem_evolution": mem_evolution,
        "failure_analyzer": failure_analyzer,
        "strategy_optimizer": strategy_optimizer,
        "knowledge_graph": knowledge_graph,
        "reflection_analytics": reflection_analytics,
        "autonomous_reflector": autonomous_reflector,
        "meta_agent": meta_agent,
    }


def main():
    console.clear()
    show_banner()

    ctx = build_agent()
    agent = ctx["agent"]
    registry = ctx["registry"]
    memory = ctx["memory"]
    session = ctx["session"]
    metrics = ctx["metrics"]
    persona_mgr = ctx["persona_mgr"]
    graph = ctx["graph"]

    show_session_info(
        session.current_session_id, len(memory), len(registry),
        persona_mgr.active_name, DEFAULT_REASONING_POLICY,
    )
    show_tools(registry)
    console.print(f"\n  [{DIM}]Type [bold]help[/bold] for commands, [bold]exit[/bold] to quit.[/]\n")

    callbacks = {
        "on_thinking": on_thinking, "on_tool_selected": on_tool_selected,
        "on_tool_result": on_tool_result, "on_reflection": on_reflection,
        "on_plan": on_plan,
    }

    last_graph = None

    while True:
        try:
            query = Prompt.ask(f"[bold {BRAND}]❯[/]")
        except (KeyboardInterrupt, EOFError):
            console.print(f"\n  [{DIM}]Goodbye! 👋[/]\n")
            break

        if not query.strip():
            continue
        cmd = query.strip().lower()

        # ── Commands ─────────────────────────────────────────
        if cmd in ("exit", "quit"):
            console.print(f"\n  [{DIM}]Session ended. Goodbye! 👋[/]\n")
            break
        if cmd == "help": show_help(); continue
        if cmd == "tools": show_tools(registry); continue
        if cmd == "memory": show_memory(memory); continue
        if cmd == "metrics": show_metrics(metrics); continue
        if cmd == "personas": show_personas(persona_mgr); continue

        # ── Phase 7: Desktop UI & Voice ───────────────────────
        if cmd == "ui":
            console.print(f"\n  [{ACCENT}]🖥️  Launching desktop UI...[/]\n")
            try:
                from app.ui.app import launch_desktop_app
                launch_desktop_app(ctx)
            except ImportError as e:
                console.print(f"  [{ERROR}]Missing dependency: {e}[/]")
                console.print(f"  [{DIM}]Install with: pip install customtkinter openai-whisper pyttsx3 sounddevice numpy[/]")
            except Exception as e:
                console.print(f"  [{ERROR}]UI launch failed: {e}[/]")
            continue
        if cmd == "voice":
            console.print(f"\n  [{ACCENT}]🎤 Voice mode enabled. Speak or type 'voice off' to disable.[/]\n")
            try:
                from app.voice.agent import VoiceAgent
                from app.config import (
                    WHISPER_MODEL, VOICE_LANGUAGE, VOICE_MODE,
                    VOICE_SILENCE_THRESHOLD, VOICE_RECORD_SECONDS,
                    VOICE_TTS_RATE, VOICE_TTS_VOLUME, VOICE_WAKE_WORD,
                )
                voice_agent = VoiceAgent(
                    context=ctx,
                    whisper_model=WHISPER_MODEL,
                    language=VOICE_LANGUAGE,
                    voice_mode=VOICE_MODE,
                    silence_threshold=VOICE_SILENCE_THRESHOLD,
                    record_seconds=VOICE_RECORD_SECONDS,
                    tts_rate=VOICE_TTS_RATE,
                    tts_volume=VOICE_TTS_VOLUME,
                    wake_word=VOICE_WAKE_WORD,
                )
                voice_agent.start()
                console.print(f"  [{SUCCESS}]✓ Voice agent started. Press Enter to capture voice, type to send text.[/]")
                while True:
                    try:
                        vinput = Prompt.ask(f"[bold {ACCENT}]🎤[/]")
                    except (KeyboardInterrupt, EOFError):
                        break
                    if vinput.strip().lower() in ("voice off", "exit", "quit"):
                        break
                    if not vinput.strip():
                        # Empty input = push-to-talk capture
                        console.print(f"  [{THINK}]⟡ Listening...[/]")
                        voice_agent.capture_and_process()
                        import time; time.sleep(6)  # Wait for capture pipeline
                        history = voice_agent.get_conversation_history()
                        if history:
                            last = history[-1]
                            console.print(f"  [{ACCENT}]You said:[/] {last.get('user', '')}")
                            console.print(Panel(
                                Markdown(last.get('response', 'No response')),
                                title=f"[bold {SUCCESS}]Response[/]",
                                border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
                            ))
                    else:
                        # Text input through voice commander
                        result = voice_agent.process_text(vinput.strip())
                        console.print(Panel(
                            Markdown(result.get('response', 'No response')),
                            title=f"[bold {SUCCESS}]Response[/]",
                            subtitle=f"[{DIM}]intent={result.get('intent', '?')}[/]",
                            border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
                        ))
                voice_agent.stop()
                console.print(f"  [{DIM}]Voice mode disabled.[/]")
            except ImportError as e:
                console.print(f"  [{ERROR}]Missing dependency: {e}[/]")
                console.print(f"  [{DIM}]Install with: pip install openai-whisper pyttsx3 sounddevice numpy[/]")
            except Exception as e:
                console.print(f"  [{ERROR}]Voice mode failed: {e}[/]")
            continue
        if cmd == "prompts":
            for p in ctx["prompt_mgr"].list_prompts():
                console.print(f"  [{ACCENT}]{p['name']}[/] ({p['size_bytes']} bytes)")
            continue
        if cmd == "providers":
            mgr = get_model_manager()
            for p in mgr.list_providers():
                marker = f"[{SUCCESS}]✓ active[/]" if p["active"] else ""
                avail = f"[{SUCCESS}]available[/]" if p["available"] else f"[{DIM}]unavailable[/]"
                console.print(f"  [{ACCENT}]{p['key']}[/] — {avail} {marker}")
            continue
        if cmd.startswith("model "):
            parts = cmd.split()
            if len(parts) == 3:
                prov, mdl = parts[1], parts[2]
                try:
                    switch_model(prov, mdl)
                    console.print(f"  [{SUCCESS}]✓ Model switched to: {prov}/{mdl}[/]")
                except Exception as e:
                    console.print(f"  [{ERROR}]Failed to switch model: {e}[/]")
            else:
                console.print(f"  [{WARN}]Usage: model <provider> <model_name>[/]")
                console.print(f"  [{DIM}]Example: model ollama llama3[/]")
            continue
        if cmd == "graph":
            if last_graph:
                last_graph.render(last_query)
            else:
                console.print(f"  [{DIM}]No execution graph yet. Run a query first.[/]")
            continue
        if cmd.startswith("persona "):
            name = cmd.split(" ", 1)[1].strip()
            try:
                persona_mgr.set_persona(name)
                console.print(f"  [{SUCCESS}]✓ Persona switched to: {name}[/]")
            except ValueError as e:
                console.print(f"  [{ERROR}]{e}[/]")
            continue
        if cmd == "session":
            show_session_info(session.current_session_id, len(memory), len(registry),
                              persona_mgr.active_name, DEFAULT_REASONING_POLICY)
            continue
        if cmd == "clear":
            console.clear(); show_banner(); continue
        if cmd.startswith("recall "):
            recall_query = cmd[7:].strip()
            results = ctx["retriever"].retrieve(recall_query, top_k=5)
            if results:
                for r in results:
                    console.print(f"  [{ACCENT}]{r.doc_id}[/] (score={r.score:.2f}) {r.text[:80]}...")
            else:
                console.print(f"  [{DIM}]No semantic memories found for '{recall_query}'[/]")
            continue
        if cmd == "knowledge":
            stats = ctx["mem_processor"].get_stats()
            rstats = ctx["retriever"].get_stats()
            console.print(f"  [{ACCENT}]Documents:[/] {stats['total_documents']}")
            console.print(f"  [{ACCENT}]Categories:[/] {stats.get('categories', {})}")
            console.print(f"  [{ACCENT}]Vectors:[/] {rstats['vector_count']}")
            console.print(f"  [{ACCENT}]Embeddings:[/] {rstats['embedding_provider']} ({rstats['embedding_dimension']}d)")
            continue
        if cmd == "agents":
            coordinator = ctx["coordinator"]
            for cap in coordinator.list_agents():
                console.print(f"  [{ACCENT}]{cap.name}[/] ({cap.role}) — {cap.description}")
                console.print(f"    [{DIM}]Specialties: {', '.join(cap.specialties[:6])}...[/]")
            cstats = coordinator.get_stats()
            if cstats['total_tasks'] > 0:
                console.print(f"  [{DIM}]Tasks: {cstats['total_tasks']} | Avg conf: {cstats['avg_confidence']}[/]")
            continue
        if cmd.startswith("delegate "):
            dquery = cmd[9:].strip()
            coordinator = ctx["coordinator"]
            with console.status(f"[{ACCENT}]Delegating to specialist...", spinner="dots"):
                result = coordinator.run(dquery, mode="critique")
            console.print(f"\n  [{ACCENT}]Agent:[/] {result.primary_agent}")
            console.print(f"  [{ACCENT}]Confidence:[/] {result.confidence:.0%}")
            console.print(f"  [{ACCENT}]Duration:[/] {result.total_duration_ms:.0f}ms")
            console.print(Panel(
                Markdown(result.response),
                title=f"[bold {SUCCESS}]{result.primary_agent.title()} Response[/]",
                border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
            ))
            if result.critique:
                console.print(Panel(
                    Markdown(result.critique),
                    title=f"[bold {WARN}]Critic Evaluation[/]",
                    border_style=WARN, box=box.ROUNDED, padding=(1, 2),
                ))
            continue
        if cmd.startswith("team "):
            tquery = cmd[5:].strip()
            coordinator = ctx["coordinator"]
            with console.status(f"[{ACCENT}]Running multi-agent team...", spinner="dots"):
                result = coordinator.run(tquery, mode="parallel")
            console.print(f"\n  [{ACCENT}]Agents used:[/] {', '.join(t.assigned_to for t in result.tasks)}")
            console.print(f"  [{ACCENT}]Primary:[/] {result.primary_agent}")
            console.print(f"  [{ACCENT}]Confidence:[/] {result.confidence:.0%}")
            console.print(Panel(
                Markdown(result.response),
                title=f"[bold {SUCCESS}]Multi-Agent Response[/]",
                border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
            ))
            continue

        # ── Phase 5: Autonomous Workflow ──────────────────────
        if cmd.startswith("goal "):
            goal_desc = cmd[5:].strip()
            executive = ctx["executive"]
            console.print(f"\n  [{ACCENT}]🎯 Starting autonomous workflow...[/]")
            console.print(f"  [{DIM}]Goal: {goal_desc}[/]\n")
            with console.status(f"[{ACCENT}]Executing autonomous workflow...", spinner="dots"):
                result = executive.execute(goal_desc, mode="workflow")
            console.print(f"  [{ACCENT}]Route:[/] {result.route}")
            console.print(f"  [{ACCENT}]Confidence:[/] {result.confidence:.0%}")
            console.print(f"  [{ACCENT}]Duration:[/] {result.duration_ms:.0f}ms")
            meta = result.metadata
            if "steps_completed" in meta:
                console.print(f"  [{ACCENT}]Steps:[/] {meta['steps_completed']}/{meta['steps_total']}")
            if "plan_versions" in meta and meta["plan_versions"] > 1:
                console.print(f"  [{WARN}]Re-planned:[/] {meta['plan_versions']} versions")
            console.print(Panel(
                Markdown(result.response),
                title=f"[bold {SUCCESS}]Workflow Result[/]",
                border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
            ))
            if meta.get("step_summaries"):
                st = Table(title="Step Summary", box=box.SIMPLE, title_style=f"bold {ACCENT}",
                           header_style=f"bold {ACCENT}", border_style=DIM)
                st.add_column("#", width=3)
                st.add_column("Action", width=12)
                st.add_column("Description", max_width=30)
                st.add_column("Status", width=10)
                st.add_column("Time", width=8)
                for s in meta["step_summaries"]:
                    sc = SUCCESS if s["status"] == "completed" else ERROR
                    st.add_row(
                        str(s["step"]), s["action"], s["description"][:30],
                        f"[{sc}]{s['status']}[/]", f"{s['duration_ms']:.0f}ms",
                    )
                console.print(st)
            continue
        if cmd.startswith("browse "):
            url = cmd[7:].strip()
            executive = ctx["executive"]
            console.print(f"\n  [{ACCENT}]🌐 Browsing: {url}[/]\n")
            with console.status(f"[{ACCENT}]Loading page...", spinner="dots"):
                result = executive.execute(url, mode="browse")
            meta = result.metadata
            if meta.get("title"):
                console.print(f"  [{ACCENT}]Title:[/] {meta['title']}")
            if meta.get("url"):
                console.print(f"  [{ACCENT}]URL:[/] {meta['url']}")
            console.print(f"  [{ACCENT}]Backend:[/] {meta.get('backend', '?')}")
            console.print(Panel(
                result.response[:2000],
                title=f"[bold {SUCCESS}]Browser Result[/]",
                border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
            ))
            continue
        if cmd == "workflows":
            executive = ctx["executive"]
            wf_engine = executive.workflow_engine
            completed = wf_engine.list_workflows()
            checkpoints = wf_engine.list_checkpoints()
            if completed:
                wt = Table(title="Completed Workflows", box=box.SIMPLE_HEAVY,
                           title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
                wt.add_column("ID", width=10)
                wt.add_column("Goal", max_width=35)
                wt.add_column("Steps")
                wt.add_column("Status")
                wt.add_column("Confidence")
                for w in completed:
                    sc = SUCCESS if w["status"] == "completed" else ERROR
                    wt.add_row(w["id"], w["goal"], w["steps"], f"[{sc}]{w['status']}[/]", w["confidence"])
                console.print(wt)
            else:
                console.print(f"  [{DIM}]No completed workflows yet.[/]")
            if checkpoints:
                console.print(f"\n  [{ACCENT}]Resumable checkpoints:[/]")
                for cp in checkpoints:
                    console.print(f"    [{WARN}]{cp['workflow_id']}[/] — {cp['goal']} (step {cp['step']}, {cp['status']})")
            continue
        if cmd.startswith("resume "):
            wf_id = cmd[7:].strip()
            executive = ctx["executive"]
            console.print(f"\n  [{ACCENT}]Resuming workflow: {wf_id}[/]\n")
            with console.status(f"[{ACCENT}]Resuming...", spinner="dots"):
                result = executive.workflow_engine.resume_workflow(wf_id)
            if result:
                console.print(Panel(
                    Markdown(result.final_response),
                    title=f"[bold {SUCCESS}]Resumed Workflow Result[/]",
                    border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
                ))
            else:
                console.print(f"  [{ERROR}]No checkpoint found for: {wf_id}[/]")
            continue
        if cmd == "executive":
            executive = ctx["executive"]
            stats = executive.get_stats()
            et = Table(title="Executive Orchestrator", box=box.SIMPLE_HEAVY,
                       title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
            et.add_column("Metric", style=f"bold {ACCENT}")
            et.add_column("Value", style="white")
            et.add_row("Total Executions", str(stats["total_executions"]))
            et.add_row("Avg Confidence", f"{stats['avg_confidence']:.0%}")
            for route, count in stats.get("route_distribution", {}).items():
                et.add_row(f"Route: {route}", str(count))
            wf = stats.get("workflow_stats", {})
            et.add_row("Workflows Completed", str(wf.get("completed", 0)))
            et.add_row("Workflows Failed", str(wf.get("failed", 0)))
            et.add_row("Active Checkpoints", str(wf.get("checkpoints", 0)))
            console.print(et)
            continue

        # ── Model Orchestration Commands ─────────────────────
        if cmd == "models":
            model_orch = ctx["model_orch"]
            matrix = model_orch.get_capability_matrix()
            if matrix:
                mt = Table(title="Discovered Models & Capabilities", box=box.SIMPLE_HEAVY,
                           title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
                mt.add_column("Model", style=f"bold white", max_width=25)
                mt.add_column("Runtime", width=7)
                mt.add_column("Reason", width=10, style=ACCENT)
                mt.add_column("Code", width=6)
                mt.add_column("Speed", width=6)
                mt.add_column("Analysis", width=8)
                mt.add_column("Overall", width=8)
                mt.add_column("Best At", width=10)
                for m in matrix:
                    rt_color = SUCCESS if m["runtime"] == "local" else ACCENT
                    mt.add_row(
                        m["model"], f"[{rt_color}]{m['runtime']}[/]",
                        m["reasoning"], m["coding"], m["speed"],
                        m["analysis"], f"[bold]{m['overall']}[/]", m["best_at"],
                    )
                console.print(mt)
                # Hardware info
                hw = model_orch._hw_profile
                if hw:
                    console.print(f"\n  [{ACCENT}]Hardware:[/] {hw.cpu_cores} cores, "
                                  f"{hw.ram_total_gb:.0f}GB RAM"
                                  f"{', GPU: ' + hw.gpu_name + f' ({hw.gpu_vram_gb}GB)' if hw.gpu_available else ', No GPU'}")
                    console.print(f"  [{ACCENT}]Max local model:[/] {hw.max_local_model_gb:.0f}GB | "
                                  f"Recommended quant: {hw.recommended_quantization}")
            else:
                console.print(f"  [{DIM}]No models discovered. Run model scan.[/]")
            continue
        if cmd == "model-assign":
            model_orch = ctx["model_orch"]
            assignments = model_orch.get_assignments()
            if assignments:
                at = Table(title="Agent → Model Assignments", box=box.SIMPLE_HEAVY,
                           title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
                at.add_column("Agent", style=f"bold {ACCENT}", width=12)
                at.add_column("Model", style="white", max_width=25)
                at.add_column("Reason", style=DIM, max_width=30)
                at.add_column("Override", width=8)
                for agent_name, info in assignments.items():
                    ov = f"[{WARN}]Yes[/]" if info["overridden"] else f"[{DIM}]No[/]"
                    at.add_row(agent_name, info["model"], info["reason"], ov)
                console.print(at)

                # Fallback chains
                chains = model_orch.fallback.get_chains()
                console.print(f"\n  [{ACCENT}]Fallback chains:[/]")
                for chain_name, chain_models in chains.items():
                    console.print(f"    [{ACCENT}]{chain_name}:[/] {' → '.join(chain_models[:4])}")
            else:
                console.print(f"  [{DIM}]No assignments yet.[/]")
            continue

        # ── Phase 6: Cognitive Optimization Commands ──────────
        if cmd == "cognitive":
            meta = ctx["meta_agent"]
            health = meta.get_cognitive_health()
            ct = Table(title="Cognitive Health Dashboard", box=box.SIMPLE_HEAVY,
                       title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
            ct.add_column("Subsystem", style=f"bold {ACCENT}", width=22)
            ct.add_column("Status", width=10)
            ct.add_column("Details", style="white", max_width=40)
            status_colors = {"healthy": SUCCESS, "active": SUCCESS, "learning": ACCENT,
                             "idle": DIM, "empty": DIM, "warning": WARN, "critical": ERROR}
            for name, data in health.get("subsystems", {}).items():
                s = data.get("status", "unknown")
                sc = status_colors.get(s, DIM)
                details = ", ".join(f"{k}={v}" for k, v in data.items() if k != "status")
                ct.add_row(name.replace("_", " ").title(), f"[{sc}]{s}[/]", details[:40])
            console.print(ct)
            overall = health.get("overall_status", "unknown")
            oc = status_colors.get(overall, DIM)
            console.print(f"\n  [{oc}]Overall: {overall.upper()}[/] | Cycles: {health.get('optimization_cycles', 0)}")
            continue
        if cmd == "optimize":
            meta = ctx["meta_agent"]
            console.print(f"\n  [{ACCENT}]🧠 Running cognitive optimization cycle...[/]\n")
            with console.status(f"[{ACCENT}]Optimizing...", spinner="dots"):
                result = meta.run_optimization_cycle()
            console.print(f"  [{SUCCESS}]✓ Cycle #{result['cycle']} completed[/]")
            for step_name, step_data in result.get("steps", {}).items():
                if isinstance(step_data, dict) and "error" in step_data:
                    console.print(f"    [{ERROR}]✗ {step_name}: {step_data['error']}[/]")
                else:
                    console.print(f"    [{SUCCESS}]✓ {step_name}[/]")
            # Show recommendations if any
            ref = result.get("steps", {}).get("autonomous_reflection", {})
            recs = ref.get("recommendations", [])
            if recs:
                console.print(f"\n  [{ACCENT}]Recommendations:[/]")
                for r in recs:
                    console.print(f"    [{WARN}]→ {r}[/]")
            continue
        if cmd == "failures":
            fa = ctx["failure_analyzer"]
            stats = fa.get_stats()
            if stats["total_failures"] == 0:
                console.print(f"  [{SUCCESS}]No failures recorded yet — system is clean![/]")
                continue
            ft = Table(title="Failure Analysis", box=box.SIMPLE_HEAVY,
                       title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
            ft.add_column("Metric", style=f"bold {ACCENT}")
            ft.add_column("Value", style="white")
            ft.add_row("Total Failures", str(stats["total_failures"]))
            ft.add_row("Recovery Rate", f"{stats['recovery_rate']:.0%}")
            ft.add_row("Hallucination Rate", f"{stats['hallucination_rate']:.0%}")
            ft.add_row("Avg Retries", str(stats.get("avg_retry_count", 0)))
            ft.add_row("Patterns Detected", str(stats.get("patterns_detected", 0)))
            console.print(ft)
            # Error distribution
            dist = stats.get("error_distribution", {})
            if dist:
                console.print(f"\n  [{ACCENT}]Error Distribution:[/]")
                for etype, count in sorted(dist.items(), key=lambda x: x[1], reverse=True):
                    console.print(f"    [{WARN}]{etype}:[/] {count}")
            # Top patterns
            patterns = fa.get_patterns()[:3]
            if patterns:
                console.print(f"\n  [{ACCENT}]Top Patterns:[/]")
                for p in patterns:
                    console.print(
                        f"    [{ERROR}]{p['error_type']}[/] + [{ACCENT}]{p['tool']}[/] "
                        f"({p['occurrences']}x, recovery: {p['recovery_rate']:.0%})"
                    )
            continue
        if cmd == "graph-k":
            kg = ctx["knowledge_graph"]
            stats = kg.get_stats()
            if stats["total_concepts"] == 0:
                console.print(f"  [{DIM}]Knowledge graph is empty. Ask some queries to populate it.[/]")
                continue
            gt = Table(title="Knowledge Graph", box=box.SIMPLE_HEAVY,
                       title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
            gt.add_column("Metric", style=f"bold {ACCENT}")
            gt.add_column("Value", style="white")
            gt.add_row("Total Concepts", str(stats["total_concepts"]))
            gt.add_row("Total Relationships", str(stats["total_relationships"]))
            gt.add_row("Avg Frequency", str(stats.get("avg_frequency", 0)))
            console.print(gt)
            # Top concepts
            top = stats.get("top_concepts", [])
            if top:
                console.print(f"\n  [{ACCENT}]Top Concepts:[/]")
                for c in top[:8]:
                    console.print(f"    [{BRAND}]{c['concept']}[/] (freq: {c['frequency']})")
            # Mermaid export
            mermaid = kg.export_mermaid(max_nodes=15)
            console.print(f"\n  [{DIM}]Mermaid diagram (copy to mermaid.live):[/]")
            console.print(f"  [{DIM}]{mermaid[:200]}{'...' if len(mermaid) > 200 else ''}[/]")
            continue
        if cmd == "strategies":
            so = ctx["strategy_optimizer"]
            stats = so.get_stats()
            if stats["total_records"] == 0:
                console.print(f"  [{DIM}]No strategy data yet. Ask some queries to build the performance matrix.[/]")
                continue
            st_t = Table(title="Strategy Performance", box=box.SIMPLE_HEAVY,
                         title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
            st_t.add_column("Metric", style=f"bold {ACCENT}")
            st_t.add_column("Value", style="white")
            st_t.add_row("Total Records", str(stats["total_records"]))
            st_t.add_row("Query Types Seen", str(stats["query_types_seen"]))
            st_t.add_row("Tools Used", str(stats["tools_used"]))
            st_t.add_row("Overall Success", f"{stats['overall_success_rate']:.0%}")
            st_t.add_row("Avg Quality", f"{stats.get('avg_quality', 0):.2f}")
            console.print(st_t)
            # Performance matrix
            matrix = so.get_performance_matrix()
            if matrix:
                console.print(f"\n  [{ACCENT}]Performance Matrix (QueryType × Tool):[/]")
                for qtype, tools in matrix.items():
                    console.print(f"\n    [{BRAND}]{qtype}:[/]")
                    for tool, perf in tools.items():
                        sc = SUCCESS if perf["success_rate"] >= 0.7 else (WARN if perf["success_rate"] >= 0.4 else ERROR)
                        console.print(
                            f"      [{ACCENT}]{tool}:[/] quality={perf['avg_quality']:.2f}, "
                            f"success=[{sc}]{perf['success_rate']:.0%}[/], n={perf['count']}"
                        )
            continue
        if cmd == "cognitive-report":
            meta = ctx["meta_agent"]
            report = meta.get_optimization_report()
            console.print(Panel(
                Markdown(report),
                title=f"[bold {BRAND}]Cognitive Optimization Report[/]",
                border_style=BRAND, box=box.ROUNDED, padding=(1, 2),
            ))
            continue

        # ── Phase 8: Desktop Automation commands ────────────────
        if cmd == "screenshot":
            try:
                from app.desktop.screenshot import ScreenCapture
                sc = ScreenCapture()
                result = sc.capture_full()
                if result["success"]:
                    console.print(f"  [{SUCCESS}]✓ Screenshot saved: {result['path']}[/]")
                else:
                    console.print(f"  [{ERROR}]{result.get('error')}[/]")
            except Exception as e:
                console.print(f"  [{ERROR}]Screenshot failed: {e}[/]")
            continue
        if cmd == "sysinfo":
            try:
                from app.desktop.system_info import SystemMonitor
                mon = SystemMonitor()
                info = mon.get_system_info()
                cpu = mon.get_cpu_usage(interval=0.5)
                mem = mon.get_memory_usage()
                disk = mon.get_disk_usage()
                batt = mon.get_battery()
                t = Table(title="System Info", box=box.SIMPLE_HEAVY,
                          title_style=f"bold {BRAND}", header_style=f"bold {ACCENT}", border_style=DIM)
                t.add_column("Metric", style=f"bold {ACCENT}")
                t.add_column("Value", style="white")
                t.add_row("OS", f"{info.get('os', '?')} {info.get('os_release', '')}")
                t.add_row("Hostname", info.get("hostname", "?"))
                t.add_row("CPU", f"{cpu.get('percent', '?')}% ({info.get('cpu_cores', '?')} cores)")
                t.add_row("RAM", f"{mem.get('used_gb', '?')}GB / {mem.get('total_gb', '?')}GB ({mem.get('percent', '?')}%)")
                t.add_row("Disk", f"{disk.get('used_gb', '?')}GB / {disk.get('total_gb', '?')}GB ({disk.get('percent', '?')}%)")
                if batt.get("has_battery"):
                    charging = "⚡ charging" if batt.get("charging") else "🔋 on battery"
                    t.add_row("Battery", f"{batt.get('percent', '?')}% ({charging})")
                t.add_row("Uptime", info.get("uptime", "?"))
                t.add_row("Python", info.get("python_version", "?"))
                console.print(t)
            except Exception as e:
                console.print(f"  [{ERROR}]System info failed: {e}[/]")
            continue
        if cmd.startswith("launch "):
            app_name = cmd[7:].strip()
            try:
                from app.desktop.launcher import AppLauncher
                launcher = AppLauncher()
                result = launcher.launch(app_name)
                if result["success"]:
                    console.print(f"  [{SUCCESS}]✓ Launched {app_name} (PID: {result.get('pid', 'N/A')})[/]")
                else:
                    console.print(f"  [{ERROR}]{result.get('error')}[/]")
            except Exception as e:
                console.print(f"  [{ERROR}]Launch failed: {e}[/]")
            continue
        if cmd == "desktop":
            try:
                from app.desktop.system_info import SystemMonitor
                from app.desktop.launcher import AppLauncher
                mon = SystemMonitor()
                launcher = AppLauncher()
                console.print(f"  [{ACCENT}]Desktop Automation:[/] [bold {SUCCESS}]enabled[/]")
                console.print(f"  [{ACCENT}]System Monitor:[/] {'available' if mon.available else 'unavailable (install psutil)'}")
                console.print(f"  [{ACCENT}]Apps Registered:[/] {launcher.get_status()['total_registered']}")
                console.print(f"  [{ACCENT}]Apps Available:[/] {launcher.get_status()['available']}")
                available = launcher.get_available_apps()
                if available:
                    console.print(f"  [{DIM}]Installed: {', '.join(available[:10])}{'...' if len(available) > 10 else ''}[/]")
            except Exception as e:
                console.print(f"  [{ERROR}]Desktop status failed: {e}[/]")
            continue
        if cmd == "telegram":
            try:
                from app.telegram.bot import AgentTelegramBot
                from app.config import TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USERS
                bot = AgentTelegramBot(
                    token=TELEGRAM_BOT_TOKEN,
                    allowed_users=TELEGRAM_ALLOWED_USERS,
                    context=ctx,
                )
                if not bot.configured:
                    console.print(f"  [{ERROR}]Telegram not configured. Set AGENT_TELEGRAM_TOKEN env var.[/]")
                    continue
                result = bot.start()
                if result.get("success"):
                    console.print(f"  [{SUCCESS}]✓ Telegram bot started! Send /start to your bot.[/]")
                else:
                    console.print(f"  [{ERROR}]{result.get('error')}[/]")
            except Exception as e:
                console.print(f"  [{ERROR}]Telegram failed: {e}[/]")
            continue

        # ── Process query ────────────────────────────────────
        console.print(Panel(
            f"[white]{query}[/]",
            title=f"[bold {ACCENT}]Query[/]", border_style=ACCENT,
            box=box.ROUNDED, padding=(0, 1),
        ))
        console.print()

        # Build graph for this query
        current_graph = ExecutionGraph(console)

        try:
            # Track metrics
            metrics.record_query()

            result = agent.run(query, callbacks=callbacks)
            response = result.get("response", "No response generated.")
            tool_used = result.get("tool_used", "unknown")
            confidence = result.get("confidence", 0.0)

            # Record metrics
            metrics.record_tool_execution(tool_used, 0, True)

            # Build graph nodes from steps
            for step in result.get("steps", []):
                current_graph.add_node(step.action, step.observation)

            last_graph = current_graph
            last_query = query

            # Store in advanced memory
            ctx["memory_system"].episodic.record_episode(
                query=query, response=response, tool_used=tool_used,
                steps=result.get("steps", []), confidence=confidence,
            )

            # Phase 3: Process into persistent memory + index
            if MEMORY_AUTO_INDEX:
                try:
                    doc = ctx["mem_processor"].process_interaction(
                        query=query, response=response, tool_used=tool_used,
                        steps=[s.observation for s in result.get("steps", [])],
                        confidence=confidence,
                        session_id=session.current_session_id,
                        persona=persona_mgr.active_name,
                        model=f"{LLM_PROVIDER}/{LLM_MODEL}",
                    )
                    ctx["retriever"].index_document(
                        doc_id=doc.id,
                        text=doc.get_searchable_text(),
                        metadata={
                            "importance": doc.metadata.importance_score,
                            "timestamp": doc.metadata.timestamp.isoformat(),
                            "tags": doc.metadata.tags,
                        },
                    )
                    # Sync to cloud (Google Drive or local fallback)
                    category = ctx["mem_processor"]._classify_category(
                        query, tool_used, doc.metadata.tags
                    )
                    filepath = os.path.join(
                        ctx["mem_processor"].base_dir, category, f"{doc.id}.md"
                    )
                    if os.path.exists(filepath):
                        ctx["sync_mgr"].sync_document(filepath, category)
                except Exception as e:
                    logger.error(f"Memory indexing failed: {e}")

            cs = SUCCESS if confidence >= 0.7 else (WARN if confidence >= 0.4 else ERROR)
            console.print()
            console.print(Panel(
                Markdown(response),
                title=f"[bold {SUCCESS}]Response[/]",
                subtitle=f"[{DIM}]tool={tool_used} | confidence=[{cs}]{confidence:.0%}[/] | persona={persona_mgr.active_name}[/]",
                border_style=SUCCESS, box=box.ROUNDED, padding=(1, 2),
            ))

            steps = result.get("steps", [])
            if len(steps) > 1:
                console.print(f"  [{DIM}]Completed in {len(steps)} reasoning steps[/]")

        except Exception as e:
            console.print(Panel(
                f"[{ERROR}]{e}[/]",
                title=f"[bold {ERROR}]Error[/]", border_style=ERROR, box=box.ROUNDED,
            ))

        console.print()


if __name__ == "__main__":
    main()