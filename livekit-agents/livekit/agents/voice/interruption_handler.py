"""Intelligent interruption handling for LiveKit agents.

This module provides logic to distinguish between backchanneling (passive acknowledgements)
and active interruptions based on agent state and user input content.
"""

from __future__ import annotations

import re
from typing import Sequence

from ..tokenize.basic import split_words


class InterruptionHandler:
    """Handles intelligent interruption detection based on agent state and user input."""

    def __init__(
        self,
        *,
        backchanneling_words: Sequence[str] | None = None,
        interruption_words: Sequence[str] | None = None,
    ) -> None:
        """Initialize the interruption handler.

        Args:
            backchanneling_words: List of words that should be ignored when agent is speaking.
                Default: ['yeah', 'ok', 'okay', 'hmm', 'right', 'uh-huh', 'uh huh', 'mhm', 'mm-hmm', 'aha', 'yep', 'yup']
            interruption_words: List of words that should always trigger interruption.
                Default: ['wait', 'stop', 'no', 'hold', 'pause']
        """
        # Default backchanneling words (passive acknowledgements)
        default_backchanneling = [
            "yeah",
            "ok",
            "okay",
            "hmm",
            "right",
            "uh-huh",
            "uh huh",
            "mhm",
            "mm-hmm",
            "aha",
            "yep",
            "yup",
            "sure",
            "got it",
            "i see",
            "i understand",
        ]

        # Default interruption words (active commands)
        default_interruption = [
            "wait",
            "stop",
            "no",
            "hold",
            "pause",
            "cancel",
            "abort",
        ]

        self._backchanneling_words = set(
            word.lower() for word in (backchanneling_words or default_backchanneling)
        )
        self._interruption_words = set(
            word.lower() for word in (interruption_words or default_interruption)
        )

        # Create regex patterns for word matching (handles word boundaries)
        self._backchanneling_pattern = self._create_word_pattern(self._backchanneling_words)
        self._interruption_pattern = self._create_word_pattern(self._interruption_words)

    def _create_word_pattern(self, words: set[str]) -> re.Pattern[str]:
        """Create a regex pattern that matches words with word boundaries."""
        # Escape special regex characters and join with word boundaries
        escaped_words = [re.escape(word) for word in words]
        pattern = r"\b(" + "|".join(escaped_words) + r")\b"
        return re.compile(pattern, re.IGNORECASE)

    def should_ignore_interruption(
        self, transcript: str, agent_is_speaking: bool
    ) -> bool:
        """Determine if an interruption should be ignored based on agent state and transcript.

        Args:
            transcript: The user's transcribed speech
            agent_is_speaking: Whether the agent is currently speaking

        Returns:
            True if the interruption should be ignored (agent continues speaking),
            False if the interruption should be processed (agent stops)
        """
        if not agent_is_speaking:
            # When agent is silent, never ignore - process all input normally
            return False

        # When agent is speaking, check if input contains only backchanneling
        transcript_lower = transcript.lower().strip()

        # Check for interruption words first (these always interrupt)
        if self._interruption_pattern.search(transcript_lower):
            return False  # Don't ignore - this is a real interruption

        # Check if transcript contains only backchanneling words
        # Split into words and check each
        words = split_words(transcript_lower, split_character=True)
        if not words:
            # Empty transcript - ignore
            return True

        # Check if all words are backchanneling words
        all_backchanneling = all(
            self._backchanneling_pattern.search(word) for word in words
        )

        if all_backchanneling:
            # All words are backchanneling - ignore the interruption
            return True

        # Mixed content or non-backchanneling words - don't ignore
        return False

    def is_backchanneling_only(self, transcript: str) -> bool:
        """Check if transcript contains only backchanneling words.

        Args:
            transcript: The user's transcribed speech

        Returns:
            True if transcript contains only backchanneling words
        """
        transcript_lower = transcript.lower().strip()
        words = split_words(transcript_lower, split_character=True)
        if not words:
            return False

        return all(self._backchanneling_pattern.search(word) for word in words)

    def contains_interruption_word(self, transcript: str) -> bool:
        """Check if transcript contains any interruption words.

        Args:
            transcript: The user's transcribed speech

        Returns:
            True if transcript contains interruption words
        """
        transcript_lower = transcript.lower().strip()
        return bool(self._interruption_pattern.search(transcript_lower))


