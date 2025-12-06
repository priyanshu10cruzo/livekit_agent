"""Example agent demonstrating intelligent interruption handling.

This agent shows how to use the intelligent interruption feature to distinguish
between backchanneling (passive acknowledgements) and active interruptions.
"""

import logging
import os

from dotenv import load_dotenv

from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    RunContext,
    cli,
    metrics,
    room_io,
)
from livekit.agents.llm import function_tool
from livekit.plugins import silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("myagent")

load_dotenv()


class MyAgent(Agent):
    """Example agent with intelligent interruption handling."""

    def __init__(self) -> None:
        super().__init__(
            instructions=(
                "Your name is Alex. You are a helpful assistant that explains things clearly. "
                "When explaining something, be thorough and detailed. "
                "Keep your responses natural and conversational. "
                "Do not use emojis, asterisks, markdown, or other special characters in your responses."
            )
        )

    async def on_enter(self):
        """Called when the agent enters the session."""
        # Generate an initial greeting
        self.session.generate_reply()

    @function_tool
    async def explain_history(self, context: RunContext, topic: str):
        """Explain a historical topic in detail.

        Args:
            topic: The historical topic to explain
        """
        logger.info(f"Explaining history topic: {topic}")
        return f"I'll explain {topic} in detail. This is a fascinating topic with many important aspects to cover."


server = AgentServer()


def prewarm(proc: JobProcess):
    """Preload VAD model for faster startup."""
    proc.userdata["vad"] = silero.VAD.load()


server.setup_fnc = prewarm


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    """Main entrypoint for the agent session."""
    # Configure logging context
    ctx.log_context_fields = {
        "room": ctx.room.name,
    }

    # Get backchanneling words from environment variable (optional)
    backchanneling_words = None
    if os.getenv("BACKCHANNELING_WORDS"):
        backchanneling_words = [
            word.strip()
            for word in os.getenv("BACKCHANNELING_WORDS").split(",")
        ]

    # Get interruption words from environment variable (optional)
    interruption_words = None
    if os.getenv("INTERRUPTION_WORDS"):
        interruption_words = [
            word.strip() for word in os.getenv("INTERRUPTION_WORDS").split(",")
        ]

    session = AgentSession(
        # Speech-to-text (STT) - converts user speech to text
        stt="deepgram/nova-3",
        # Large Language Model (LLM) - processes user input and generates responses
        llm="openai/gpt-4.1-mini",
        # Text-to-speech (TTS) - converts LLM text to speech
        tts="cartesia/sonic-2:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        # VAD and turn detection - determines when user is speaking
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        # Enable preemptive generation for lower latency
        preemptive_generation=True,
        # Enable intelligent interruption handling
        intelligent_interruption=True,
        # Optional: customize backchanneling words
        backchanneling_words=backchanneling_words,
        # Optional: customize interruption words
        interruption_words=interruption_words,
        # Resume false interruptions (for background noise)
        resume_false_interruption=True,
        false_interruption_timeout=1.0,
    )

    # Set up metrics collection
    usage_collector = metrics.UsageCollector()

    @session.on("metrics_collected")
    def _on_metrics_collected(ev: MetricsCollectedEvent):
        metrics.log_metrics(ev.metrics)
        usage_collector.collect(ev.metrics)

    async def log_usage():
        summary = usage_collector.get_summary()
        logger.info(f"Usage: {summary}")

    ctx.add_shutdown_callback(log_usage)

    await session.start(
        agent=MyAgent(),
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(),
        ),
    )


if __name__ == "__main__":
    cli.run_app(server)


