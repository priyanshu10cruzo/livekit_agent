"""Tests for intelligent interruption handling."""

from __future__ import annotations

import asyncio

import pytest

from livekit.agents import Agent, AgentStateChangedEvent
from livekit.agents.voice.interruption_handler import InterruptionHandler

from .fake_session import FakeActions, create_session, run_session

SESSION_TIMEOUT = 60.0


class TestInterruptionHandler:
    """Test the InterruptionHandler class directly."""

    def test_default_backchanneling_words(self):
        """Test that default backchanneling words are recognized."""
        handler = InterruptionHandler()

        # Test various backchanneling words
        assert handler.should_ignore_interruption("yeah", agent_is_speaking=True)
        assert handler.should_ignore_interruption("ok", agent_is_speaking=True)
        assert handler.should_ignore_interruption("okay", agent_is_speaking=True)
        assert handler.should_ignore_interruption("hmm", agent_is_speaking=True)
        assert handler.should_ignore_interruption("right", agent_is_speaking=True)
        assert handler.should_ignore_interruption("uh-huh", agent_is_speaking=True)
        assert handler.should_ignore_interruption("mhm", agent_is_speaking=True)
        assert handler.should_ignore_interruption("aha", agent_is_speaking=True)

    def test_default_interruption_words(self):
        """Test that default interruption words always interrupt."""
        handler = InterruptionHandler()

        # Interruption words should not be ignored
        assert not handler.should_ignore_interruption("wait", agent_is_speaking=True)
        assert not handler.should_ignore_interruption("stop", agent_is_speaking=True)
        assert not handler.should_ignore_interruption("no", agent_is_speaking=True)
        assert not handler.should_ignore_interruption("hold", agent_is_speaking=True)
        assert not handler.should_ignore_interruption("pause", agent_is_speaking=True)

    def test_mixed_input(self):
        """Test that mixed input with interruption words interrupts."""
        handler = InterruptionHandler()

        # Mixed input with interruption word should interrupt
        assert not handler.should_ignore_interruption(
            "yeah but wait", agent_is_speaking=True
        )
        assert not handler.should_ignore_interruption(
            "ok stop", agent_is_speaking=True
        )
        assert not handler.should_ignore_interruption(
            "hmm no", agent_is_speaking=True
        )

    def test_agent_silent_state(self):
        """Test that backchanneling is processed when agent is silent."""
        handler = InterruptionHandler()

        # When agent is silent, backchanneling should not be ignored
        assert not handler.should_ignore_interruption("yeah", agent_is_speaking=False)
        assert not handler.should_ignore_interruption("ok", agent_is_speaking=False)
        assert not handler.should_ignore_interruption("hmm", agent_is_speaking=False)

    def test_custom_word_lists(self):
        """Test custom backchanneling and interruption word lists."""
        handler = InterruptionHandler(
            backchanneling_words=["custom1", "custom2"],
            interruption_words=["interrupt1", "interrupt2"],
        )

        # Custom backchanneling words should be ignored when speaking
        assert handler.should_ignore_interruption("custom1", agent_is_speaking=True)
        assert handler.should_ignore_interruption("custom2", agent_is_speaking=True)

        # Custom interruption words should interrupt
        assert not handler.should_ignore_interruption(
            "interrupt1", agent_is_speaking=True
        )
        assert not handler.should_ignore_interruption(
            "interrupt2", agent_is_speaking=True
        )

        # Default words should not work with custom lists
        assert not handler.should_ignore_interruption("yeah", agent_is_speaking=True)
        assert handler.should_ignore_interruption("wait", agent_is_speaking=True)

    def test_case_insensitive(self):
        """Test that word matching is case-insensitive."""
        handler = InterruptionHandler()

        # Case variations should work
        assert handler.should_ignore_interruption("YEAH", agent_is_speaking=True)
        assert handler.should_ignore_interruption("Yeah", agent_is_speaking=True)
        assert handler.should_ignore_interruption("OK", agent_is_speaking=True)
        assert not handler.should_ignore_interruption("STOP", agent_is_speaking=True)
        assert not handler.should_ignore_interruption("Wait", agent_is_speaking=True)

    def test_multiple_backchanneling_words(self):
        """Test multiple backchanneling words in sequence."""
        handler = InterruptionHandler()

        # Multiple backchanneling words should be ignored
        assert handler.should_ignore_interruption(
            "yeah ok hmm", agent_is_speaking=True
        )
        assert handler.should_ignore_interruption(
            "right uh-huh", agent_is_speaking=True
        )

    def test_empty_transcript(self):
        """Test that empty transcript is ignored."""
        handler = InterruptionHandler()

        # Empty transcript should be ignored
        assert handler.should_ignore_interruption("", agent_is_speaking=True)
        assert handler.should_ignore_interruption("   ", agent_is_speaking=True)


class TestIntelligentInterruptionIntegration:
    """Integration tests for intelligent interruption in agent sessions."""

    @pytest.mark.asyncio
    async def test_backchanneling_ignored_while_speaking(self):
        """Test that backchanneling is ignored when agent is speaking."""
        speed = 5.0
        actions = FakeActions()

        # Agent starts speaking
        actions.add_llm("This is a long explanation about history.", ttft=0.1, duration=0.3)
        actions.add_tts(3.0, ttfb=0.2, duration=0.3)  # Agent speaks from 0.6s to 3.6s

        # User says "yeah" while agent is speaking (at 1.0s)
        actions.add_user_speech(1.0, 0.5, "yeah", stt_delay=0.1)

        session = create_session(
            actions,
            speed_factor=speed,
            extra_kwargs={"intelligent_interruption": True},
        )
        agent = Agent(instructions="You are a helpful assistant.")

        agent_state_events: list[AgentStateChangedEvent] = []

        session.on("agent_state_changed", agent_state_events.append)

        t_origin = await asyncio.wait_for(run_session(session, agent), timeout=SESSION_TIMEOUT)

        # Agent should continue speaking through the backchanneling
        # Find when agent transitions to speaking
        speaking_events = [
            ev for ev in agent_state_events if ev.new_state == "speaking"
        ]
        listening_events = [
            ev for ev in agent_state_events if ev.new_state == "listening"
        ]

        # Agent should have started speaking
        assert len(speaking_events) > 0

        # If agent was interrupted, it would transition to listening
        # We check that agent doesn't transition to listening prematurely
        # (i.e., the "yeah" didn't cause an interruption)
        if len(listening_events) > 0:
            # If there's a listening event, it should be after the speech completes
            # (not immediately after "yeah")
            first_listening = listening_events[0].created_at - t_origin
            # Should be after speech completes (around 3.6s / speed)
            assert first_listening >= 3.0 / speed

    @pytest.mark.asyncio
    async def test_interruption_word_stops_agent(self):
        """Test that interruption words stop the agent immediately."""
        speed = 5.0
        actions = FakeActions()

        # Agent starts speaking
        actions.add_llm("This is a long explanation.", ttft=0.1, duration=0.3)
        actions.add_tts(3.0, ttfb=0.2, duration=0.3)  # Agent speaks from 0.6s to 3.6s

        # User says "stop" while agent is speaking (at 1.0s)
        actions.add_user_speech(1.0, 0.5, "stop", stt_delay=0.1)

        session = create_session(
            actions,
            speed_factor=speed,
            extra_kwargs={"intelligent_interruption": True},
        )
        agent = Agent(instructions="You are a helpful assistant.")

        agent_state_events: list[AgentStateChangedEvent] = []

        session.on("agent_state_changed", agent_state_events.append)

        t_origin = await asyncio.wait_for(run_session(session, agent), timeout=SESSION_TIMEOUT)

        # Agent should be interrupted
        listening_events = [
            ev for ev in agent_state_events if ev.new_state == "listening"
        ]

        # Should have transitioned to listening (interrupted)
        assert len(listening_events) > 0

        # The interruption should happen soon after "stop" is detected
        first_listening = listening_events[0].created_at - t_origin
        # Should be around 1.0s + stt_delay (0.1s) = 1.1s / speed
        assert first_listening < 2.0 / speed  # Should interrupt quickly

    @pytest.mark.asyncio
    async def test_backchanneling_processed_when_silent(self):
        """Test that backchanneling is processed when agent is silent."""
        speed = 5.0
        actions = FakeActions()

        # User says "yeah" when agent is silent
        actions.add_user_speech(0.5, 1.0, "yeah", stt_delay=0.2)
        # Agent should respond to "yeah"
        actions.add_llm("Great, let's continue.", ttft=0.1, duration=0.2)
        actions.add_tts(1.5, ttfb=0.2, duration=0.2)

        session = create_session(
            actions,
            speed_factor=speed,
            extra_kwargs={"intelligent_interruption": True},
        )
        agent = Agent(instructions="You are a helpful assistant.")

        conversation_events = []

        session.on("conversation_item_added", conversation_events.append)

        t_origin = await asyncio.wait_for(run_session(session, agent), timeout=SESSION_TIMEOUT)

        # Should have conversation items
        assert len(conversation_events) >= 2

        # First should be user saying "yeah"
        assert conversation_events[0].item.role == "user"
        assert "yeah" in conversation_events[0].item.text_content.lower()

        # Second should be agent responding
        assert conversation_events[1].item.role == "assistant"

    @pytest.mark.asyncio
    async def test_mixed_input_with_interruption(self):
        """Test that mixed input with interruption words interrupts."""
        speed = 5.0
        actions = FakeActions()

        # Agent starts speaking
        actions.add_llm("This is a long explanation.", ttft=0.1, duration=0.3)
        actions.add_tts(3.0, ttfb=0.2, duration=0.3)

        # User says "yeah but wait" while agent is speaking
        actions.add_user_speech(1.0, 0.8, "yeah but wait", stt_delay=0.1)

        session = create_session(
            actions,
            speed_factor=speed,
            extra_kwargs={"intelligent_interruption": True},
        )
        agent = Agent(instructions="You are a helpful assistant.")

        agent_state_events: list[AgentStateChangedEvent] = []

        session.on("agent_state_changed", agent_state_events.append)

        t_origin = await asyncio.wait_for(run_session(session, agent), timeout=SESSION_TIMEOUT)

        # Should interrupt because "wait" is present
        listening_events = [
            ev for ev in agent_state_events if ev.new_state == "listening"
        ]

        assert len(listening_events) > 0
        first_listening = listening_events[0].created_at - t_origin
        # Should interrupt quickly (not wait for full speech)
        assert first_listening < 2.0 / speed


