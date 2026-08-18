"""
VoiceCommander — Intent parsing and command routing.

The brain of the voice agent. Parses transcribed text into intents
and routes them to the appropriate agent subsystem:
  - Agent Core (direct queries)
  - Agent Coordinator (delegate, team)
  - Workflow Engine (autonomous goals)
  - Browser Agent (web scraping)
  - Model Orchestrator (model switching)
  - MetaLearningAgent (cognitive health, optimization)
  - Memory Pipeline (recall, search)
  - System Config (persona, policy, settings)
"""

from __future__ import annotations

import logging
import re
from typing import Any, Optional

logger = logging.getLogger("agent.voice.commander")


# ─── Intent Definitions ────────────────────────────────────────

class CommandIntent:
    """Represents a parsed voice command."""

    def __init__(
        self,
        intent: str,
        action: str,
        query: str = "",
        params: dict | None = None,
    ):
        self.intent = intent      # e.g. "delegate", "search", "switch_persona"
        self.action = action      # e.g. "coordinator.run", "agent.run"
        self.query = query        # the query/argument extracted
        self.params = params or {}

    def __repr__(self):
        return f"CommandIntent({self.intent}, action={self.action}, query='{self.query[:40]}')"


# ─── Intent Patterns ────────────────────────────────────────────

INTENT_PATTERNS = [
    # System commands
    (r"^(?:exit|quit|stop|shutdown)\b", "exit", "system.exit"),
    (r"^(?:pause|stop listening)\b", "pause", "system.pause"),
    (r"^(?:resume|start listening|wake up)\b", "resume", "system.resume"),
    (r"^(?:help|what can you do|commands)\b", "help", "system.help"),
    (r"^clear\b", "clear", "system.clear"),

    # Multi-agent delegation
    (r"^(?:delegate|send to|ask the expert)\s+(.+)", "delegate", "coordinator.single"),
    (r"^(?:team|ask the team|multi.?agent|all agents)\s+(.+)", "team", "coordinator.parallel"),

    # Workflow / Autonomous
    (r"^(?:goal|workflow|start a? ?workflow|autonomous)\s+(.+)", "goal", "executive.workflow"),
    (r"^(?:browse|open|visit|navigate)\s+(https?://\S+)", "browse", "executive.browse"),
    (r"^(?:browse|visit|navigate)\s+(.+)", "browse", "executive.browse"),
    (r"^(?:resume workflow|continue workflow)\s*(.*)$", "resume_workflow", "executive.resume"),
    (r"^(?:workflows|show workflows)\b", "list_workflows", "executive.list"),

    # Cognitive commands
    (r"^(?:cognitive|cognitive health|brain health|mental health)\b", "cognitive", "cognitive.health"),
    (r"^(?:optimize|run optimization|self.?improve)\b", "optimize", "cognitive.optimize"),
    (r"^(?:failures|show failures|failure analysis)\b", "failures", "cognitive.failures"),
    (r"^(?:strategies|show strategies|strategy performance)\b", "strategies", "cognitive.strategies"),
    (r"^(?:knowledge graph|show graph|graph)\b", "graph_k", "cognitive.graph"),
    (r"^(?:cognitive report|full report)\b", "cognitive_report", "cognitive.report"),

    # Memory commands
    (r"^(?:recall|remember|memory search)\s+(.+)", "recall", "memory.recall"),
    (r"^(?:memory|show memory|recent memory)\b", "memory", "memory.list"),
    (r"^(?:knowledge|semantic memory)\b", "knowledge", "memory.knowledge"),

    # Model / Persona switching
    (r"^(?:switch persona|persona|be)\s+(\w+)\b", "switch_persona", "config.persona"),
    (r"^(?:switch model|model|use model)\s+(\w+)\s+(\w+)\b", "switch_model", "config.model"),
    (r"^(?:personas|list personas|show personas)\b", "list_personas", "config.list_personas"),
    (r"^(?:models|show models|list models)\b", "list_models", "config.list_models"),
    (r"^(?:model.?assign|assignments)\b", "model_assign", "config.assignments"),
    (r"^(?:providers|show providers)\b", "list_providers", "config.list_providers"),

    # Metrics / Status
    (r"^(?:metrics|performance|stats)\b", "metrics", "system.metrics"),
    (r"^(?:session|session info)\b", "session", "system.session"),
    (r"^(?:tools|show tools|list tools)\b", "tools", "system.tools"),
    (r"^(?:agents|show agents|list agents)\b", "agents", "system.agents"),
    (r"^(?:executive|executive stats)\b", "executive_stats", "system.executive"),

    # Search explicitly
    (r"^(?:search|search for|look up|find)\s+(.+)", "search", "agent.search"),
    (r"^(?:calculate|compute|math)\s+(.+)", "calculate", "agent.calculate"),
    (r"^(?:summarize|summary of)\s+(.+)", "summarize", "agent.summarize"),

    # ── Phase 8: Desktop Automation ──────────────────────────
    # App launching
    (r"^(?:open|launch|start|run)\s+(.+)", "launch_app", "desktop.launch"),
    (r"^(?:close app|kill app|kill|quit app)\s+(.+)", "close_app", "desktop.close"),

    # Mouse/keyboard
    (r"^(?:click at|click on|click)\s+(\d+)\s*[,x ]\s*(\d+)", "click", "desktop.click"),
    (r"^(?:type|write|type text)\s+(.+)", "type_text", "desktop.type"),
    (r"^(?:hotkey|press|key)\s+(.+)", "hotkey", "desktop.hotkey"),
    (r"^scroll\s+(up|down)\s*(\d*)", "scroll", "desktop.scroll"),

    # Window management
    (r"^(?:windows|list windows|show windows|open windows)\b", "list_windows", "desktop.windows"),
    (r"^(?:focus|switch to|go to window|activate)\s+(.+)", "focus_window", "desktop.focus"),
    (r"^(?:minimize|min)\s+(.+)", "minimize_win", "desktop.minimize"),
    (r"^(?:maximize|max)\s+(.+)", "maximize_win", "desktop.maximize"),
    (r"^(?:close window)\s+(.+)", "close_window", "desktop.close_window"),

    # Screenshot
    (r"^(?:screenshot|screen capture|capture screen|take screenshot)\b", "screenshot", "desktop.screenshot"),
    (r"^(?:describe screen|what's on screen)\b", "describe_screen", "desktop.describe_screen"),

    # File operations
    (r"^(?:list files|files|ls|dir)\s+(.+)", "list_files", "desktop.files"),
    (r"^(?:find files?|search files?)\s+(.+)", "search_files", "desktop.search_files"),
    (r"^(?:file info|info)\s+(.+)", "file_info", "desktop.file_info"),
    (r"^(?:read file|cat|show file)\s+(.+)", "read_file", "desktop.read_file"),
    (r"^(?:organize|sort files)\s+(.+)", "organize_files", "desktop.organize"),

    # System info
    (r"^(?:battery|power|charge)\b", "battery", "desktop.battery"),
    (r"^(?:cpu|processor|cpu usage)\b", "cpu", "desktop.cpu"),
    (r"^(?:ram|memory usage|free memory)\b", "ram", "desktop.ram"),
    (r"^(?:disk|storage|disk space|space)\b", "disk", "desktop.disk"),
    (r"^(?:system info|system status|sysinfo)\b", "system_info", "desktop.system"),
    (r"^(?:processes|running|what's running|top)\b", "processes", "desktop.processes"),
    (r"^(?:network|ip address|internet)\b", "network", "desktop.network"),

    # Email
    (r"^(?:check email|emails|inbox|mail|check mail)\b", "check_email", "desktop.email"),
    (r"^(?:read email|open email)\s*(.*)$", "read_email", "desktop.read_email"),
    (r"^(?:send email|compose|email to)\s*(.*)$", "send_email", "desktop.send_email"),
    (r"^(?:unread|how many emails?|unread emails?)\b", "unread_count", "desktop.unread"),

    # Clipboard
    (r"^(?:clipboard|paste|what's copied|show clipboard)\b", "clipboard", "desktop.clipboard"),
    (r"^(?:copy to clipboard|copy this)\s+(.+)", "set_clipboard", "desktop.set_clipboard"),
]


class VoiceCommander:
    """
    Routes voice commands to the appropriate agent subsystem.

    Sits at the top of the agent hierarchy and can command
    every subsystem in the AI Agent System.
    """

    def __init__(self, context: dict):
        """
        Initialize with the full agent system context.

        Args:
            context: The context dict from build_agent() containing
                all subsystem instances.
        """
        self._ctx = context
        self._command_history: list[dict] = []

    def parse_intent(self, text: str) -> CommandIntent:
        """
        Parse transcribed text into a command intent.

        Tries pattern matching first, then falls back to
        agent.run() for general queries.
        """
        cleaned = text.strip().lower()

        # Try each pattern
        for pattern, intent, action in INTENT_PATTERNS:
            match = re.match(pattern, cleaned, re.IGNORECASE)
            if match:
                query = match.group(1) if match.lastindex else ""
                params = {}
                # Special case for model switching (2 capture groups)
                if intent == "switch_model" and match.lastindex and match.lastindex >= 2:
                    params["provider"] = match.group(1)
                    params["model"] = match.group(2)
                    query = f"{match.group(1)} {match.group(2)}"

                logger.debug(f"Parsed intent: {intent} (action={action}, query='{query}')")
                return CommandIntent(intent=intent, action=action, query=query, params=params)

        # Fallback: treat as a general query for the agent
        return CommandIntent(intent="query", action="agent.run", query=text.strip())

    def execute(self, intent: CommandIntent) -> dict:
        """
        Execute a parsed command intent.

        Returns:
            dict with keys: success, response, speak_text, intent
        """
        result = {
            "success": True,
            "response": "",
            "speak_text": "",
            "intent": intent.intent,
            "action": intent.action,
        }

        try:
            handler = self._get_handler(intent.action)
            if handler:
                handler_result = handler(intent)
                result.update(handler_result)
            else:
                result["response"] = f"Unknown action: {intent.action}"
                result["speak_text"] = "I don't know how to handle that command."
                result["success"] = False

        except Exception as e:
            logger.error(f"Command execution failed: {e}")
            result["response"] = f"Error: {e}"
            result["speak_text"] = f"Sorry, something went wrong: {str(e)[:100]}"
            result["success"] = False

        # Track history
        self._command_history.append({
            "intent": intent.intent,
            "query": intent.query,
            "success": result["success"],
        })

        return result

    def process(self, text: str) -> dict:
        """
        Full pipeline: parse intent → execute → return result.

        Args:
            text: Transcribed text from speech-to-text.

        Returns:
            dict with response, speak_text, intent, success
        """
        intent = self.parse_intent(text)
        return self.execute(intent)

    def _get_handler(self, action: str):
        """Map action strings to handler methods."""
        handlers = {
            # System
            "system.exit": self._handle_exit,
            "system.pause": self._handle_pause,
            "system.resume": self._handle_resume,
            "system.help": self._handle_help,
            "system.clear": self._handle_clear,
            "system.metrics": self._handle_metrics,
            "system.session": self._handle_session,
            "system.tools": self._handle_tools,
            "system.agents": self._handle_agents,
            "system.executive": self._handle_executive,

            # Agent core
            "agent.run": self._handle_agent_query,
            "agent.search": self._handle_agent_search,
            "agent.calculate": self._handle_agent_calculate,
            "agent.summarize": self._handle_agent_summarize,

            # Coordinator
            "coordinator.single": self._handle_delegate,
            "coordinator.parallel": self._handle_team,

            # Executive
            "executive.workflow": self._handle_workflow,
            "executive.browse": self._handle_browse,
            "executive.resume": self._handle_resume_workflow,
            "executive.list": self._handle_list_workflows,

            # Cognitive
            "cognitive.health": self._handle_cognitive_health,
            "cognitive.optimize": self._handle_optimize,
            "cognitive.failures": self._handle_failures,
            "cognitive.strategies": self._handle_strategies,
            "cognitive.graph": self._handle_knowledge_graph,
            "cognitive.report": self._handle_cognitive_report,

            # Memory
            "memory.recall": self._handle_recall,
            "memory.list": self._handle_memory_list,
            "memory.knowledge": self._handle_knowledge,

            # Config
            "config.persona": self._handle_switch_persona,
            "config.model": self._handle_switch_model,
            "config.list_personas": self._handle_list_personas,
            "config.list_models": self._handle_list_models,
            "config.assignments": self._handle_assignments,
            "config.list_providers": self._handle_list_providers,

            # Desktop (Phase 8)
            "desktop.launch": self._handle_launch_app,
            "desktop.close": self._handle_close_app,
            "desktop.click": self._handle_click,
            "desktop.type": self._handle_type_text,
            "desktop.hotkey": self._handle_hotkey,
            "desktop.scroll": self._handle_scroll,
            "desktop.windows": self._handle_list_windows,
            "desktop.focus": self._handle_focus_window,
            "desktop.minimize": self._handle_minimize_window,
            "desktop.maximize": self._handle_maximize_window,
            "desktop.close_window": self._handle_close_window,
            "desktop.screenshot": self._handle_screenshot,
            "desktop.describe_screen": self._handle_describe_screen,
            "desktop.files": self._handle_list_files,
            "desktop.search_files": self._handle_search_files,
            "desktop.file_info": self._handle_file_info,
            "desktop.read_file": self._handle_read_file,
            "desktop.organize": self._handle_organize_files,
            "desktop.battery": self._handle_battery,
            "desktop.cpu": self._handle_cpu,
            "desktop.ram": self._handle_ram,
            "desktop.disk": self._handle_disk,
            "desktop.system": self._handle_system_info,
            "desktop.processes": self._handle_processes,
            "desktop.network": self._handle_network,
            "desktop.email": self._handle_check_email,
            "desktop.read_email": self._handle_read_email,
            "desktop.send_email": self._handle_send_email,
            "desktop.unread": self._handle_unread_count,
            "desktop.clipboard": self._handle_clipboard_get,
            "desktop.set_clipboard": self._handle_clipboard_set,
        }
        return handlers.get(action)

    # ─── System Handlers ───────────────────────────────────────

    def _handle_exit(self, intent):
        return {
            "response": "Shutting down. Goodbye!",
            "speak_text": "Goodbye! Shutting down now.",
            "exit": True,
        }

    def _handle_pause(self, intent):
        return {
            "response": "Voice listening paused.",
            "speak_text": "I've paused listening. Say resume or click the mic to restart.",
            "pause_voice": True,
        }

    def _handle_resume(self, intent):
        return {
            "response": "Voice listening resumed.",
            "speak_text": "I'm listening again.",
            "resume_voice": True,
        }

    def _handle_help(self, intent):
        commands = (
            "Here's what I can do: "
            "Ask me anything and I'll find the answer. "
            "Say 'delegate' to route a query to a specialist agent. "
            "Say 'team' for multi-agent collaboration. "
            "Say 'goal' to start an autonomous workflow. "
            "Say 'browse' followed by a URL to scrape a webpage. "
            "Say 'cognitive' to check my brain health. "
            "Say 'optimize' to run a self-improvement cycle. "
            "Say 'recall' to search past memories. "
            "Say 'persona' followed by a name to switch my personality. "
            "Say 'exit' to shut down."
        )
        return {"response": commands, "speak_text": commands}

    def _handle_clear(self, intent):
        return {"response": "Screen cleared.", "speak_text": "Done."}

    def _handle_metrics(self, intent):
        metrics = self._ctx.get("metrics")
        if metrics:
            s = metrics.get_summary()
            text = (
                f"Total queries: {s['total_queries']}. "
                f"Tool executions: {s['total_tool_executions']}. "
                f"Failures: {s['tool_failures']}."
            )
            return {"response": str(s), "speak_text": text}
        return {"response": "No metrics available.", "speak_text": "No metrics available yet."}

    def _handle_session(self, intent):
        session = self._ctx.get("session")
        memory = self._ctx.get("memory")
        text = f"Session: {session.current_session_id}. Memory entries: {len(memory)}."
        return {"response": text, "speak_text": text}

    def _handle_tools(self, intent):
        registry = self._ctx.get("registry")
        tools = [m.name for m in registry.list_tools()]
        text = f"Available tools: {', '.join(tools)}."
        return {"response": text, "speak_text": text}

    def _handle_agents(self, intent):
        coordinator = self._ctx.get("coordinator")
        if coordinator:
            agents = coordinator.list_agents()
            names = [a.name for a in agents]
            text = f"Specialist agents: {', '.join(names)}."
            return {"response": text, "speak_text": text}
        return {"response": "No agents.", "speak_text": "No specialist agents configured."}

    def _handle_executive(self, intent):
        executive = self._ctx.get("executive")
        if executive:
            stats = executive.get_stats()
            text = (
                f"Executive stats: {stats['total_executions']} executions, "
                f"average confidence {stats['avg_confidence']:.0%}."
            )
            return {"response": str(stats), "speak_text": text}
        return {"response": "No executive.", "speak_text": "Executive orchestrator not available."}

    # ─── Agent Core Handlers ───────────────────────────────────

    def _handle_agent_query(self, intent):
        agent = self._ctx.get("agent")
        result = agent.run(intent.query)
        response = result.get("response", "No response.")
        tool = result.get("tool_used", "unknown")
        conf = result.get("confidence", 0)

        # Track metrics
        metrics = self._ctx.get("metrics")
        if metrics:
            metrics.record_query()
            metrics.record_tool_execution(tool, 0, True)

        speak = self._truncate_for_speech(response)
        return {
            "response": response,
            "speak_text": speak,
            "tool_used": tool,
            "confidence": conf,
        }

    def _handle_agent_search(self, intent):
        intent.query = intent.query
        return self._handle_agent_query(intent)

    def _handle_agent_calculate(self, intent):
        return self._handle_agent_query(intent)

    def _handle_agent_summarize(self, intent):
        return self._handle_agent_query(intent)

    # ─── Coordinator Handlers ──────────────────────────────────

    def _handle_delegate(self, intent):
        coordinator = self._ctx.get("coordinator")
        if not coordinator:
            return {"response": "No coordinator.", "speak_text": "Multi-agent system not available."}

        result = coordinator.run(intent.query, mode="critique")
        speak = self._truncate_for_speech(result.response)
        return {
            "response": result.response,
            "speak_text": f"The {result.primary_agent} agent says: {speak}",
            "agent": result.primary_agent,
            "confidence": result.confidence,
        }

    def _handle_team(self, intent):
        coordinator = self._ctx.get("coordinator")
        if not coordinator:
            return {"response": "No coordinator.", "speak_text": "Multi-agent system not available."}

        result = coordinator.run(intent.query, mode="parallel")
        speak = self._truncate_for_speech(result.response)
        agents_used = ", ".join(t.assigned_to for t in result.tasks)
        return {
            "response": result.response,
            "speak_text": f"The team of {agents_used} responded: {speak}",
            "agents": agents_used,
            "confidence": result.confidence,
        }

    # ─── Executive Handlers ────────────────────────────────────

    def _handle_workflow(self, intent):
        executive = self._ctx.get("executive")
        if not executive:
            return {"response": "No executive.", "speak_text": "Workflow engine not available."}

        result = executive.execute(intent.query, mode="workflow")
        speak = self._truncate_for_speech(result.response)
        return {
            "response": result.response,
            "speak_text": f"Workflow completed. {speak}",
            "confidence": result.confidence,
        }

    def _handle_browse(self, intent):
        executive = self._ctx.get("executive")
        if not executive:
            return {"response": "No executive.", "speak_text": "Browser agent not available."}

        # Ensure URL has scheme
        url = intent.query
        if not url.startswith("http"):
            url = f"https://{url}"

        result = executive.execute(url, mode="browse")
        speak = self._truncate_for_speech(result.response, max_len=150)
        return {
            "response": result.response,
            "speak_text": f"Page loaded. {speak}",
        }

    def _handle_resume_workflow(self, intent):
        executive = self._ctx.get("executive")
        if not executive:
            return {"response": "No executive.", "speak_text": "Workflow engine not available."}

        wf_id = intent.query.strip()
        if wf_id:
            result = executive.workflow_engine.resume_workflow(wf_id)
            if result:
                speak = self._truncate_for_speech(result.final_response)
                return {"response": result.final_response, "speak_text": speak}
            return {"response": f"No checkpoint: {wf_id}", "speak_text": f"No checkpoint found for workflow {wf_id}."}
        return {"response": "Specify workflow ID.", "speak_text": "Please specify the workflow ID to resume."}

    def _handle_list_workflows(self, intent):
        executive = self._ctx.get("executive")
        if not executive:
            return {"response": "No executive.", "speak_text": "Workflow engine not available."}

        workflows = executive.workflow_engine.list_workflows()
        if workflows:
            text = f"{len(workflows)} workflows completed."
            return {"response": str(workflows), "speak_text": text}
        return {"response": "No workflows.", "speak_text": "No completed workflows yet."}

    # ─── Cognitive Handlers ────────────────────────────────────

    def _handle_cognitive_health(self, intent):
        meta = self._ctx.get("meta_agent")
        if not meta:
            return {"response": "No cognitive agent.", "speak_text": "Cognitive system not available."}

        health = meta.get_cognitive_health()
        overall = health.get("overall_status", "unknown")
        cycles = health.get("optimization_cycles", 0)
        subsystem_statuses = []
        for name, data in health.get("subsystems", {}).items():
            s = data.get("status", "unknown")
            subsystem_statuses.append(f"{name.replace('_', ' ')}: {s}")

        speak = (
            f"Overall cognitive health: {overall}. "
            f"{cycles} optimization cycles completed. "
            f"Subsystems: {'. '.join(subsystem_statuses)}."
        )
        return {"response": str(health), "speak_text": speak}

    def _handle_optimize(self, intent):
        meta = self._ctx.get("meta_agent")
        if not meta:
            return {"response": "No cognitive agent.", "speak_text": "Cognitive system not available."}

        result = meta.run_optimization_cycle()
        cycle = result.get("cycle", 0)
        steps = result.get("steps", {})
        succeeded = sum(1 for v in steps.values() if isinstance(v, dict) and "error" not in v)

        speak = f"Optimization cycle {cycle} completed. {succeeded} out of {len(steps)} subsystems succeeded."
        return {"response": str(result), "speak_text": speak}

    def _handle_failures(self, intent):
        fa = self._ctx.get("failure_analyzer")
        if not fa:
            return {"response": "No failure analyzer.", "speak_text": "Failure analysis not available."}

        stats = fa.get_stats()
        total = stats.get("total_failures", 0)
        if total == 0:
            return {"response": "No failures.", "speak_text": "No failures recorded. System is clean!"}

        recovery = stats.get("recovery_rate", 0)
        speak = f"{total} failures recorded. Recovery rate: {recovery:.0%}."
        return {"response": str(stats), "speak_text": speak}

    def _handle_strategies(self, intent):
        so = self._ctx.get("strategy_optimizer")
        if not so:
            return {"response": "No optimizer.", "speak_text": "Strategy optimizer not available."}

        stats = so.get_stats()
        total = stats.get("total_records", 0)
        if total == 0:
            return {"response": "No data.", "speak_text": "No strategy data yet. Ask some queries first."}

        success = stats.get("overall_success_rate", 0)
        speak = f"{total} strategy records. Overall success rate: {success:.0%}."
        return {"response": str(stats), "speak_text": speak}

    def _handle_knowledge_graph(self, intent):
        kg = self._ctx.get("knowledge_graph")
        if not kg:
            return {"response": "No knowledge graph.", "speak_text": "Knowledge graph not available."}

        stats = kg.get_stats()
        concepts = stats.get("total_concepts", 0)
        rels = stats.get("total_relationships", 0)
        speak = f"Knowledge graph has {concepts} concepts and {rels} relationships."
        return {"response": str(stats), "speak_text": speak}

    def _handle_cognitive_report(self, intent):
        meta = self._ctx.get("meta_agent")
        if not meta:
            return {"response": "No cognitive agent.", "speak_text": "Cognitive system not available."}

        report = meta.get_optimization_report()
        speak = self._truncate_for_speech(report, max_len=200)
        return {"response": report, "speak_text": speak}

    # ─── Memory Handlers ──────────────────────────────────────

    def _handle_recall(self, intent):
        retriever = self._ctx.get("retriever")
        if retriever:
            results = retriever.retrieve(intent.query, top_k=3)
            if results:
                top = results[0]
                speak = f"Found {len(results)} memories. Best match: {top.text[:150]}."
                return {"response": str([r.text[:200] for r in results]), "speak_text": speak}
        return {"response": "No memories found.", "speak_text": f"No memories found for {intent.query}."}

    def _handle_memory_list(self, intent):
        memory = self._ctx.get("memory")
        entries = memory.retrieve_latest(5)
        if entries:
            speak = f"{len(entries)} recent memories. Last query: {entries[-1].query[:80]}."
            return {"response": str([(e.query, e.tool_used) for e in entries]), "speak_text": speak}
        return {"response": "No memories.", "speak_text": "No memory entries yet."}

    def _handle_knowledge(self, intent):
        mem_processor = self._ctx.get("mem_processor")
        retriever = self._ctx.get("retriever")
        if mem_processor and retriever:
            stats = mem_processor.get_stats()
            rstats = retriever.get_stats()
            speak = (
                f"Semantic memory has {stats['total_documents']} documents "
                f"and {rstats['vector_count']} vectors."
            )
            return {"response": str({**stats, **rstats}), "speak_text": speak}
        return {"response": "No memory system.", "speak_text": "Semantic memory not available."}

    # ─── Config Handlers ──────────────────────────────────────

    def _handle_switch_persona(self, intent):
        persona_mgr = self._ctx.get("persona_mgr")
        if persona_mgr:
            try:
                persona_mgr.set_persona(intent.query)
                speak = f"Switched to {intent.query} persona."
                return {"response": speak, "speak_text": speak}
            except ValueError as e:
                return {"response": str(e), "speak_text": f"Unknown persona: {intent.query}."}
        return {"response": "No persona manager.", "speak_text": "Persona system not available."}

    def _handle_switch_model(self, intent):
        from app.provider import switch_model
        try:
            prov = intent.params.get("provider", "")
            model = intent.params.get("model", "")
            switch_model(prov, model)
            speak = f"Switched to {prov}/{model}."
            return {"response": speak, "speak_text": speak}
        except Exception as e:
            return {"response": str(e), "speak_text": f"Failed to switch model: {e}"}

    def _handle_list_personas(self, intent):
        persona_mgr = self._ctx.get("persona_mgr")
        if persona_mgr:
            personas = persona_mgr.list_personas()
            names = [p["name"] for p in personas]
            speak = f"Available personas: {', '.join(names)}."
            return {"response": str(personas), "speak_text": speak}
        return {"response": "No persona manager.", "speak_text": "Persona system not available."}

    def _handle_list_models(self, intent):
        model_orch = self._ctx.get("model_orch")
        if model_orch:
            matrix = model_orch.get_capability_matrix()
            if matrix:
                names = [m["model"] for m in matrix]
                speak = f"{len(names)} models available: {', '.join(names[:5])}."
                return {"response": str(matrix), "speak_text": speak}
        return {"response": "No models.", "speak_text": "No models discovered."}

    def _handle_assignments(self, intent):
        model_orch = self._ctx.get("model_orch")
        if model_orch:
            assignments = model_orch.get_assignments()
            if assignments:
                pairs = [f"{a}: {info['model']}" for a, info in assignments.items()]
                speak = f"Agent assignments: {'. '.join(pairs[:4])}."
                return {"response": str(assignments), "speak_text": speak}
        return {"response": "No assignments.", "speak_text": "No model assignments yet."}

    def _handle_list_providers(self, intent):
        from app.provider import get_model_manager
        mgr = get_model_manager()
        providers = mgr.list_providers()
        names = [p["key"] for p in providers]
        speak = f"Available providers: {', '.join(names)}."
        return {"response": str(providers), "speak_text": speak}

    # ─── Utilities ────────────────────────────────────────────

    @staticmethod
    def _truncate_for_speech(text: str, max_len: int = 300) -> str:
        """Truncate text for comfortable speech output."""
        # Strip markdown formatting
        clean = re.sub(r'[#*_`\[\]()]', '', text)
        clean = re.sub(r'\n+', '. ', clean)
        clean = re.sub(r'\s+', ' ', clean).strip()

        if len(clean) > max_len:
            # Cut at sentence boundary
            cut = clean[:max_len]
            last_period = cut.rfind('.')
            if last_period > max_len // 2:
                cut = cut[:last_period + 1]
            else:
                cut = cut + "..."
            return cut
        return clean

    def get_history(self) -> list[dict]:
        """Return command history."""
        return self._command_history[-50:]

    def get_stats(self) -> dict:
        """Return commander stats."""
        total = len(self._command_history)
        success = sum(1 for c in self._command_history if c["success"])
        intents = {}
        for c in self._command_history:
            intents[c["intent"]] = intents.get(c["intent"], 0) + 1
        return {
            "total_commands": total,
            "success_rate": success / total if total else 0,
            "intent_distribution": intents,
        }

    # ─── Desktop Handlers (Phase 8) ─────────────────────────────

    def _get_launcher(self):
        if not hasattr(self, '_launcher'):
            from app.desktop.launcher import AppLauncher
            from app.config import DATA_DIR
            import os
            self._launcher = AppLauncher(
                registry_file=os.path.join(DATA_DIR, "app_registry.json")
            )
        return self._launcher

    def _get_window_mgr(self):
        if not hasattr(self, '_window_mgr'):
            from app.desktop.windows import WindowManager
            self._window_mgr = WindowManager()
        return self._window_mgr

    def _get_automation(self):
        if not hasattr(self, '_automation'):
            from app.desktop.automation import DesktopAutomation
            self._automation = DesktopAutomation()
        return self._automation

    def _get_file_ops(self):
        if not hasattr(self, '_file_ops'):
            from app.desktop.file_ops import FileOperations
            self._file_ops = FileOperations()
        return self._file_ops

    def _get_system_mon(self):
        if not hasattr(self, '_system_mon'):
            from app.desktop.system_info import SystemMonitor
            self._system_mon = SystemMonitor()
        return self._system_mon

    def _get_screenshot(self):
        if not hasattr(self, '_screenshot'):
            from app.desktop.screenshot import ScreenCapture
            self._screenshot = ScreenCapture()
        return self._screenshot

    def _get_clipboard(self):
        if not hasattr(self, '_clipboard_mgr'):
            from app.desktop.clipboard import ClipboardManager
            self._clipboard_mgr = ClipboardManager()
        return self._clipboard_mgr

    def _get_email_agent(self):
        if not hasattr(self, '_email_agent'):
            from app.desktop.email_agent import EmailAgent
            self._email_agent = EmailAgent()
        return self._email_agent

    def _handle_launch_app(self, intent):
        result = self._get_launcher().launch(intent.query)
        if result["success"]:
            return {
                "response": f"Launched {intent.query} (PID: {result.get('pid', 'N/A')})",
                "speak_text": f"Opening {intent.query}.",
            }
        return {
            "response": result.get("error", "Failed to launch"),
            "speak_text": f"Could not open {intent.query}.",
        }

    def _handle_close_app(self, intent):
        result = self._get_launcher().kill(intent.query)
        if result["success"]:
            killed = result.get("killed", [])
            return {
                "response": f"Killed {len(killed)} process(es) matching '{intent.query}'",
                "speak_text": f"Closed {intent.query}.",
            }
        return {"response": result.get("error"), "speak_text": f"Could not close {intent.query}."}

    def _handle_click(self, intent):
        try:
            parts = intent.query.split()
            x, y = int(parts[0]), int(parts[1]) if len(parts) > 1 else (0, 0)
        except (ValueError, IndexError):
            x, y = None, None
        result = self._get_automation().click(x, y)
        return {"response": f"Clicked at ({x}, {y})", "speak_text": "Clicked."}

    def _handle_type_text(self, intent):
        self._get_automation().type_text(intent.query)
        return {"response": f"Typed: {intent.query}", "speak_text": "Typed the text."}

    def _handle_hotkey(self, intent):
        keys = [k.strip() for k in intent.query.replace('+', ' ').split()]
        self._get_automation().hotkey(*keys)
        return {"response": f"Pressed: {'+'.join(keys)}", "speak_text": f"Pressed {' '.join(keys)}."}

    def _handle_scroll(self, intent):
        direction = "down"
        clicks = 3
        if intent.params.get("direction"):
            direction = intent.params["direction"]
        self._get_automation().scroll(clicks, direction)
        return {"response": f"Scrolled {direction}", "speak_text": f"Scrolled {direction}."}

    def _handle_list_windows(self, intent):
        result = self._get_window_mgr().list_windows()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Window manager unavailable."}
        wins = result["windows"]
        lines = [f"  • {w['title']}" + (" (active)" if w.get('active') else "") for w in wins[:15]]
        text = f"Open windows ({result['count']}):\n" + "\n".join(lines)
        speak = f"There are {result['count']} windows open."
        return {"response": text, "speak_text": speak}

    def _handle_focus_window(self, intent):
        result = self._get_window_mgr().focus_window(intent.query)
        if result["success"]:
            return {"response": f"Focused: {result['window']}", "speak_text": f"Switched to {intent.query}."}
        return {"response": result.get("error"), "speak_text": f"Could not find window {intent.query}."}

    def _handle_minimize_window(self, intent):
        result = self._get_window_mgr().minimize_window(intent.query)
        if result["success"]:
            return {"response": f"Minimized: {result['window']}", "speak_text": f"Minimized {intent.query}."}
        return {"response": result.get("error"), "speak_text": f"Could not minimize {intent.query}."}

    def _handle_maximize_window(self, intent):
        result = self._get_window_mgr().maximize_window(intent.query)
        if result["success"]:
            return {"response": f"Maximized: {result['window']}", "speak_text": f"Maximized {intent.query}."}
        return {"response": result.get("error"), "speak_text": f"Could not maximize {intent.query}."}

    def _handle_close_window(self, intent):
        result = self._get_window_mgr().close_window(intent.query)
        if result["success"]:
            return {"response": f"Closed window: {result['window']}", "speak_text": f"Closed {intent.query}."}
        return {"response": result.get("error"), "speak_text": f"Could not close window {intent.query}."}

    def _handle_screenshot(self, intent):
        result = self._get_screenshot().capture_full()
        if result["success"]:
            return {
                "response": f"Screenshot saved: {result['path']}",
                "speak_text": "Screenshot taken.",
                "screenshot_path": result["path"],
            }
        return {"response": result.get("error"), "speak_text": "Could not take screenshot."}

    def _handle_describe_screen(self, intent):
        result = self._get_screenshot().describe_screen()
        return {"response": result.get("description", "N/A"), "speak_text": "Screen captured."}

    def _handle_list_files(self, intent):
        result = self._get_file_ops().list_dir(intent.query or ".")
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Could not list files."}
        entries = result["entries"]
        lines = []
        for e in entries[:20]:
            icon = "📁" if e["type"] == "directory" else "📄"
            size = f" ({FileOperations._human_size(e['size'])})" if e.get("size") else ""
            lines.append(f"  {icon} {e['name']}{size}")
        text = f"Files in {result['path']} ({result['count']} items):\n" + "\n".join(lines)
        return {"response": text, "speak_text": f"Found {result['count']} items."}

    def _handle_search_files(self, intent):
        parts = intent.query.split(" in ", 1)
        pattern = parts[0].strip()
        root = parts[1].strip() if len(parts) > 1 else "."
        result = self._get_file_ops().search_files(pattern, root)
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Search failed."}
        matches = result["matches"]
        lines = [f"  📄 {m['name']} ({m['path']})" for m in matches[:10]]
        text = f"Found {result['count']} files matching '{pattern}':\n" + "\n".join(lines)
        return {"response": text, "speak_text": f"Found {result['count']} matching files."}

    def _handle_file_info(self, intent):
        result = self._get_file_ops().get_file_info(intent.query)
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "File not found."}
        text = (f"Name: {result['name']}\nSize: {result['size_human']}\n"
                f"Type: {result['type']}\nModified: {result['modified']}")
        return {"response": text, "speak_text": f"{result['name']} is {result['size_human']}."}

    def _handle_read_file(self, intent):
        result = self._get_file_ops().read_file(intent.query)
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Could not read file."}
        content = result["content"][:2000]
        trunc = " (truncated)" if result.get("truncated") else ""
        return {"response": f"Contents of {intent.query}{trunc}:\n\n{content}",
                "speak_text": f"Read {result['size']} bytes from file."}

    def _handle_organize_files(self, intent):
        result = self._get_file_ops().organize_by_type(intent.query)
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Organization failed."}
        cats = result.get("categories", {})
        lines = [f"  {k}: {v} files" for k, v in cats.items()]
        text = f"Organized {result['total_moved']} files:\n" + "\n".join(lines)
        return {"response": text, "speak_text": f"Organized {result['total_moved']} files."}

    def _handle_battery(self, intent):
        result = self._get_system_mon().get_battery()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Cannot read battery."}
        if not result.get("has_battery"):
            return {"response": "No battery detected (desktop PC).", "speak_text": "No battery detected."}
        pct = result["percent"]
        charging = "charging" if result["charging"] else "on battery"
        return {"response": f"Battery: {pct}% ({charging}), {result.get('time_remaining', 'N/A')} remaining",
                "speak_text": f"Battery is at {pct} percent, {charging}."}

    def _handle_cpu(self, intent):
        result = self._get_system_mon().get_cpu_usage(interval=0.5)
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Cannot read CPU."}
        return {"response": f"CPU: {result['percent']}% ({result['cores']} cores, {result.get('frequency_mhz', '?')} MHz)",
                "speak_text": f"CPU usage is {result['percent']} percent."}

    def _handle_ram(self, intent):
        result = self._get_system_mon().get_memory_usage()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Cannot read memory."}
        return {"response": f"RAM: {result['used_gb']}GB / {result['total_gb']}GB ({result['percent']}%)",
                "speak_text": f"RAM usage is {result['percent']} percent. {result['available_gb']} gigabytes available."}

    def _handle_disk(self, intent):
        result = self._get_system_mon().get_disk_usage()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Cannot read disk."}
        return {"response": f"Disk: {result['used_gb']}GB / {result['total_gb']}GB ({result['percent']}% used), {result['free_gb']}GB free",
                "speak_text": f"Disk is {result['percent']} percent full. {result['free_gb']} gigabytes free."}

    def _handle_system_info(self, intent):
        result = self._get_system_mon().get_system_info()
        lines = [f"  {k}: {v}" for k, v in result.items() if k != "success"]
        return {"response": "System Info:\n" + "\n".join(lines),
                "speak_text": f"Running {result.get('os', 'unknown')} with {result.get('cpu_cores', '?')} cores and {result.get('ram_total_gb', '?')} GB RAM."}

    def _handle_processes(self, intent):
        result = self._get_system_mon().get_running_processes()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Cannot read processes."}
        lines = [f"  {p['name']}: CPU {p['cpu']}%, MEM {p['memory']}%" for p in result["top"]]
        text = f"Top processes ({result['total_processes']} total):\n" + "\n".join(lines)
        return {"response": text, "speak_text": f"{result['total_processes']} processes running."}

    def _handle_network(self, intent):
        result = self._get_system_mon().get_network()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Cannot read network."}
        return {"response": f"Network: {result['hostname']} ({result['ip_address']})\n  Sent: {result['bytes_sent_mb']}MB, Received: {result['bytes_recv_mb']}MB",
                "speak_text": f"IP address is {result['ip_address']}."}

    def _handle_check_email(self, intent):
        agent = self._get_email_agent()
        if not agent.configured:
            return {"response": "Email not configured. Set AGENT_EMAIL and AGENT_EMAIL_PASSWORD env vars.",
                    "speak_text": "Email is not configured."}
        result = agent.get_inbox(5)
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Could not check email."}
        lines = [f"  📧 {m['from']}: {m['subject']}" for m in result["messages"]]
        text = f"Inbox ({result['count']} recent):\n" + "\n".join(lines)
        return {"response": text, "speak_text": f"You have {result['count']} recent emails."}

    def _handle_read_email(self, intent):
        agent = self._get_email_agent()
        result = agent.read_email(intent.query)
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Could not read email."}
        text = f"From: {result['from']}\nSubject: {result['subject']}\nDate: {result['date']}\n\n{result['body'][:1000]}"
        return {"response": text, "speak_text": f"Email from {result['from']} about {result['subject']}."}

    def _handle_send_email(self, intent):
        return {"response": "Email sending requires structured input (to, subject, body). Use the desktop UI or Telegram for sending emails.",
                "speak_text": "Email sending requires more details. Use the desktop UI."}

    def _handle_unread_count(self, intent):
        agent = self._get_email_agent()
        if not agent.configured:
            return {"response": "Email not configured.", "speak_text": "Email is not configured."}
        result = agent.count_unread()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Could not check unread."}
        n = result["unread"]
        return {"response": f"Unread emails: {n}", "speak_text": f"You have {n} unread emails."}

    def _handle_clipboard_get(self, intent):
        result = self._get_clipboard().get_text()
        if not result["success"]:
            return {"response": result.get("error"), "speak_text": "Clipboard unavailable."}
        text = result.get("text", "")
        preview = text[:500] if text else "(empty)"
        return {"response": f"Clipboard ({result['length']} chars):\n{preview}",
                "speak_text": f"Clipboard has {result['length']} characters."}

    def _handle_clipboard_set(self, intent):
        result = self._get_clipboard().set_text(intent.query)
        if result["success"]:
            return {"response": f"Copied to clipboard ({result['length']} chars)",
                    "speak_text": "Copied to clipboard."}
        return {"response": result.get("error"), "speak_text": "Could not set clipboard."}
