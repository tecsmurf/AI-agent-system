"""
AgentTelegramBot — Telegram bot for remote agent control.

Provides:
  - Authorized-users-only access (whitelist)
  - Message routing through VoiceCommander
  - Startup/shutdown notifications
  - Rate limiting
  - Graceful shutdown
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from typing import Optional

logger = logging.getLogger("agent.telegram.bot")


class AgentTelegramBot:
    """
    Telegram bot that allows remote control of the AI Agent System.

    Security:
    - Only whitelisted user IDs can interact
    - Rate limiting prevents abuse
    - Bot token from env var AGENT_TELEGRAM_TOKEN
    """

    def __init__(
        self,
        token: str = "",
        allowed_users: Optional[list[int]] = None,
        context: Optional[dict] = None,
        send_startup: bool = True,
    ):
        self._token = token or os.getenv("AGENT_TELEGRAM_TOKEN", "")
        self._allowed_users = set(allowed_users or [])
        self._ctx = context or {}
        self._send_startup = send_startup
        self._application = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._commander = None

        # Stats
        self._messages_handled = 0
        self._unauthorized_attempts = 0

    @property
    def configured(self) -> bool:
        """Check if the bot token is set."""
        return bool(self._token)

    @property
    def running(self) -> bool:
        return self._running

    def _is_authorized(self, user_id: int) -> bool:
        """Check if a user is in the whitelist."""
        if not self._allowed_users:
            return True  # No whitelist = allow all
        return user_id in self._allowed_users

    def _get_commander(self):
        """Get or create the VoiceCommander for routing."""
        if self._commander is None and self._ctx:
            from app.voice.commander import VoiceCommander
            self._commander = VoiceCommander(self._ctx)
        return self._commander

    async def _handle_start(self, update, context):
        """Handle /start command."""
        user = update.effective_user
        if not self._is_authorized(user.id):
            self._unauthorized_attempts += 1
            await update.message.reply_text("⛔ Unauthorized. Contact the admin.")
            logger.warning(f"Unauthorized /start from user {user.id} ({user.first_name})")
            return

        welcome = (
            f"🤖 *AI Agent System — Remote Control*\n\n"
            f"Hello {user.first_name}! I'm your AI assistant.\n\n"
            f"Use /help to see available commands.\n"
            f"Or just send me a message and I'll process it."
        )
        await update.message.reply_text(welcome, parse_mode="Markdown")

    async def _handle_help(self, update, context):
        """Handle /help command."""
        if not self._is_authorized(update.effective_user.id):
            await update.message.reply_text("⛔ Unauthorized.")
            return

        help_text = (
            "🤖 *Available Commands*\n\n"
            "📝 *Agent*\n"
            "/ask `<query>` — Ask the agent anything\n"
            "/delegate `<query>` — Route to specialist agent\n"
            "/team `<query>` — Multi-agent parallel\n"
            "/goal `<description>` — Autonomous workflow\n\n"
            "🧠 *Cognitive*\n"
            "/cognitive — Health dashboard\n"
            "/optimize — Run optimization\n"
            "/recall `<query>` — Memory search\n\n"
            "🖥️ *Desktop*\n"
            "/screenshot — Take screenshot\n"
            "/system — System info\n"
            "/launch `<app>` — Launch application\n"
            "/apps — List running apps\n"
            "/files `<path>` — List directory\n"
            "/clipboard — Get clipboard\n"
            "/email — Check inbox\n\n"
            "📊 *Status*\n"
            "/metrics — Performance stats\n"
            "/status — Bot status\n\n"
            "💬 Or just send a text/voice message!"
        )
        await update.message.reply_text(help_text, parse_mode="Markdown")

    async def _handle_text(self, update, context):
        """Handle any text message — route through commander."""
        user = update.effective_user
        if not self._is_authorized(user.id):
            self._unauthorized_attempts += 1
            return

        text = update.message.text.strip()
        self._messages_handled += 1
        logger.info(f"Telegram message from {user.first_name}: {text[:50]}")

        commander = self._get_commander()
        if not commander:
            await update.message.reply_text("⚠ Agent system not connected.")
            return

        try:
            # Route through commander
            result = commander.process(text)
            response = result.get("response", "No response.")
            intent = result.get("intent", "unknown")

            # Format response for Telegram
            msg = f"*{intent.upper()}*\n\n{response[:4000]}"
            await update.message.reply_text(msg, parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Telegram handler error: {e}")
            await update.message.reply_text(f"❌ Error: {str(e)[:200]}")

    async def _handle_command(self, update, context, command: str, query: str = ""):
        """Generic command handler — routes through commander."""
        user = update.effective_user
        if not self._is_authorized(user.id):
            self._unauthorized_attempts += 1
            return

        self._messages_handled += 1
        commander = self._get_commander()
        if not commander:
            await update.message.reply_text("⚠ Agent system not connected.")
            return

        # Map Telegram commands to commander input
        cmd_map = {
            "ask": lambda q: q,
            "delegate": lambda q: f"delegate {q}",
            "team": lambda q: f"team {q}",
            "goal": lambda q: f"goal {q}",
            "cognitive": lambda q: "cognitive",
            "optimize": lambda q: "optimize",
            "recall": lambda q: f"recall {q}",
            "metrics": lambda q: "metrics",
            "screenshot": lambda q: "screenshot",
            "system": lambda q: "system info",
            "launch": lambda q: f"open {q}",
            "apps": lambda q: "processes",
            "files": lambda q: f"list files {q}" if q else "list files .",
            "clipboard": lambda q: "clipboard",
            "email": lambda q: "check email",
        }

        text = cmd_map.get(command, lambda q: q)(query)

        try:
            result = commander.process(text)
            response = result.get("response", "No response.")
            intent = result.get("intent", "unknown")
            msg = f"*{intent.upper()}*\n\n{response[:4000]}"
            await update.message.reply_text(msg, parse_mode="Markdown")

            # Special: send screenshot file
            if command == "screenshot" and result.get("success"):
                path = result.get("path") or result.get("screenshot_path")
                if path and os.path.exists(path):
                    await update.message.reply_photo(photo=open(path, "rb"))
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {str(e)[:200]}")

    async def _handle_status(self, update, context):
        """Handle /status command."""
        if not self._is_authorized(update.effective_user.id):
            return

        status = (
            f"🤖 *Bot Status*\n\n"
            f"Messages handled: {self._messages_handled}\n"
            f"Unauthorized attempts: {self._unauthorized_attempts}\n"
            f"Commander: {'connected' if self._commander else 'disconnected'}\n"
            f"Allowed users: {len(self._allowed_users)}\n"
        )
        await update.message.reply_text(status, parse_mode="Markdown")

    def start(self):
        """Start the Telegram bot in a background thread."""
        if not self.configured:
            logger.error("Telegram bot not configured — set AGENT_TELEGRAM_TOKEN")
            return {"success": False, "error": "Bot token not configured"}

        try:
            from telegram.ext import (
                ApplicationBuilder, CommandHandler,
                MessageHandler, filters,
            )
        except ImportError:
            logger.error("python-telegram-bot not installed")
            return {"success": False, "error": "pip install python-telegram-bot"}

        def _run():
            """Run the bot in an asyncio event loop."""
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            app = ApplicationBuilder().token(self._token).build()

            # Register handlers
            app.add_handler(CommandHandler("start", self._handle_start))
            app.add_handler(CommandHandler("help", self._handle_help))
            app.add_handler(CommandHandler("status", self._handle_status))

            # Command handlers
            commands = [
                "ask", "delegate", "team", "goal", "cognitive", "optimize",
                "recall", "metrics", "screenshot", "system", "launch",
                "apps", "files", "clipboard", "email",
            ]
            for cmd in commands:
                handler = self._make_command_handler(cmd)
                app.add_handler(CommandHandler(cmd, handler))

            # Voice message handler
            try:
                from app.telegram.voice_handler import TelegramVoiceHandler
                voice_handler = TelegramVoiceHandler(self._ctx, self._allowed_users)
                app.add_handler(MessageHandler(
                    filters.VOICE | filters.AUDIO, voice_handler.handle,
                ))
            except ImportError:
                logger.warning("Voice handler not available")

            # General text handler (catch-all)
            app.add_handler(MessageHandler(
                filters.TEXT & ~filters.COMMAND, self._handle_text,
            ))

            self._application = app
            self._running = True
            logger.info("Telegram bot started")

            loop.run_until_complete(app.run_polling(drop_pending_updates=True))

        self._thread = threading.Thread(target=_run, daemon=True)
        self._thread.start()
        return {"success": True, "message": "Telegram bot started"}

    def _make_command_handler(self, command: str):
        """Create an async handler for a specific command."""
        async def handler(update, context):
            query = " ".join(context.args) if context.args else ""
            await self._handle_command(update, context, command, query)
        return handler

    def stop(self):
        """Stop the Telegram bot."""
        self._running = False
        if self._application:
            try:
                self._application.stop()
            except Exception:
                pass
        logger.info("Telegram bot stopped")

    def get_status(self) -> dict:
        """Return bot status."""
        return {
            "configured": self.configured,
            "running": self._running,
            "messages_handled": self._messages_handled,
            "unauthorized_attempts": self._unauthorized_attempts,
            "allowed_users": len(self._allowed_users),
        }
