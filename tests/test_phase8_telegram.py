"""
Phase 8 Telegram Bot — Unit Tests.

Tests for:
  - AgentTelegramBot (config, auth, status)
  - TelegramVoiceHandler (init, auth)
  - Command routing
"""

import os
import pytest


# ─── AgentTelegramBot Tests ───────────────────────────────────

class TestAgentTelegramBot:
    """Test Telegram bot configuration and auth."""

    def test_not_configured_without_token(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="")
        assert bot.configured is False

    def test_configured_with_token(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="fake:token123")
        assert bot.configured is True

    def test_not_running_initially(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="fake:token")
        assert bot.running is False

    def test_auth_no_whitelist_allows_all(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="fake:token", allowed_users=[])
        assert bot._is_authorized(12345) is True

    def test_auth_whitelist_allows_listed(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="fake:token", allowed_users=[111, 222])
        assert bot._is_authorized(111) is True
        assert bot._is_authorized(999) is False

    def test_get_status(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="fake:token", allowed_users=[111])
        status = bot.get_status()
        assert status["configured"] is True
        assert status["running"] is False
        assert status["messages_handled"] == 0
        assert status["allowed_users"] == 1

    def test_start_without_token_fails(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="")
        result = bot.start()
        assert result["success"] is False

    def test_make_command_handler(self):
        from app.telegram.bot import AgentTelegramBot
        bot = AgentTelegramBot(token="fake:token")
        handler = bot._make_command_handler("ask")
        assert callable(handler)


# ─── TelegramVoiceHandler Tests ───────────────────────────────

class TestTelegramVoiceHandler:
    """Test Telegram voice message handler."""

    def test_init(self):
        from app.telegram.voice_handler import TelegramVoiceHandler
        handler = TelegramVoiceHandler(context={})
        assert handler._commander is None
        assert handler._transcriber is None

    def test_auth_no_whitelist(self):
        from app.telegram.voice_handler import TelegramVoiceHandler
        handler = TelegramVoiceHandler(context={}, allowed_users=set())
        assert handler._is_authorized(12345) is True

    def test_auth_whitelist(self):
        from app.telegram.voice_handler import TelegramVoiceHandler
        handler = TelegramVoiceHandler(context={}, allowed_users={111, 222})
        assert handler._is_authorized(111) is True
        assert handler._is_authorized(999) is False

    def test_get_status(self):
        from app.telegram.voice_handler import TelegramVoiceHandler
        handler = TelegramVoiceHandler(context={})
        status = handler.get_status()
        assert status["transcriber_loaded"] is False
        assert status["commander_loaded"] is False
