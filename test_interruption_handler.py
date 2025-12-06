#!/usr/bin/env python3
"""Standalone test script for interruption handler logic."""

import re
from typing import Optional, Sequence


def split_words(text: str, split_character: bool = False) -> list[str]:
    """Simple word splitter for testing."""
    if split_character:
        # Split on whitespace and punctuation
        return [w for w in re.split(r'[\s\.,!?;:]+', text) if w]
    return text.split()


class InterruptionHandler:
    """Handles intelligent interruption detection based on agent state and user input."""

    def __init__(
        self,
        *,
        backchanneling_words: Optional[Sequence[str]] = None,
        interruption_words: Optional[Sequence[str]] = None,
    ) -> None:
        """Initialize the interruption handler."""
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
        """Determine if an interruption should be ignored based on agent state and transcript."""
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


def run_tests():
    """Run test cases."""
    print("Testing InterruptionHandler...")
    print("=" * 60)

    handler = InterruptionHandler()

    test_cases = [
        # (transcript, agent_is_speaking, expected_ignore, description)
        ("yeah", True, True, "Backchanneling while speaking"),
        ("ok", True, True, "Backchanneling while speaking"),
        ("hmm", True, True, "Backchanneling while speaking"),
        ("stop", True, False, "Interruption word while speaking"),
        ("wait", True, False, "Interruption word while speaking"),
        ("no", True, False, "Interruption word while speaking"),
        ("yeah but wait", True, False, "Mixed input with interruption word"),
        ("ok stop", True, False, "Mixed input with interruption word"),
        ("yeah", False, False, "Backchanneling when silent (should process)"),
        ("ok", False, False, "Backchanneling when silent (should process)"),
        ("stop", False, False, "Interruption word when silent"),
        ("yeah ok hmm", True, True, "Multiple backchanneling words"),
        ("", True, True, "Empty transcript"),
        ("YEAH", True, True, "Case insensitive - uppercase"),
        ("Yeah", True, True, "Case insensitive - mixed case"),
        ("STOP", True, False, "Case insensitive interruption"),
    ]

    passed = 0
    failed = 0

    for transcript, speaking, expected_ignore, description in test_cases:
        result = handler.should_ignore_interruption(transcript, agent_is_speaking=speaking)
        status = "✓" if result == expected_ignore else "✗"
        if result == expected_ignore:
            passed += 1
            print(f"{status} {description}")
            print(f"   Input: '{transcript}' (agent_speaking={speaking})")
            print(f"   Result: ignore={result} (expected {expected_ignore})")
        else:
            failed += 1
            print(f"{status} {description} - FAILED")
            print(f"   Input: '{transcript}' (agent_speaking={speaking})")
            print(f"   Result: ignore={result} (expected {expected_ignore})")
        print()

    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed, {len(test_cases)} total")
    print()

    if failed == 0:
        print("🎉 All tests passed!")
        return True
    else:
        print("❌ Some tests failed!")
        return False


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)

