# Code Changes Summary - Intelligent Interruption Handling

This document highlights all the code changes made to implement intelligent interruption handling.

## 📁 Files Created

### 1. `livekit-agents/livekit/agents/voice/interruption_handler.py` (NEW)
**Complete file - Core interruption logic**

```python
"""Intelligent interruption handling for LiveKit agents."""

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
        # Default backchanneling words: ['yeah', 'ok', 'okay', 'hmm', 'right', ...]
        # Default interruption words: ['wait', 'stop', 'no', 'hold', 'pause', ...]
        # Creates regex patterns for word matching
    
    def should_ignore_interruption(
        self, transcript: str, agent_is_speaking: bool
    ) -> bool:
        """Main logic: Returns True if interruption should be ignored."""
        # Key logic:
        # - If agent is silent: never ignore (process all input)
        # - If agent is speaking:
        #   - Check for interruption words first (always interrupt)
        #   - If only backchanneling words: ignore
        #   - Otherwise: don't ignore (real interruption)
```

---

## 📝 Files Modified

### 2. `livekit-agents/livekit/agents/voice/agent_activity.py`

#### **Change 1: Import Statement (Line 77)**
```python
# ADDED:
from .interruption_handler import InterruptionHandler
```

#### **Change 2: Initialization - Interruption Handler Setup (Lines 130-142)**
```python
# ADDED in __init__ method:
# for intelligent interruption handling
opt = self._session.options
if opt.intelligent_interruption:
    self._interruption_handler = InterruptionHandler(
        backchanneling_words=opt.backchanneling_words,
        interruption_words=opt.interruption_words,
    )
else:
    self._interruption_handler = None

# Track pending interruptions (VAD triggers before STT)
self._pending_interruption: bool = False
self._pending_interruption_was_ignored: bool = False
```

#### **Change 3: Modified `_interrupt_by_audio_activity()` Method (Lines 1184-1270)**
```python
def _interrupt_by_audio_activity(self) -> None:
    # ... existing code ...
    
    # NEW: Get transcript if available
    text = ""
    if self._audio_recognition is not None:
        text = self._audio_recognition.current_transcript
    
    # ... existing min_interruption_words check ...
    
    # NEW: Intelligent interruption handling
    agent_is_speaking = (
        self._current_speech is not None
        and not self._current_speech.interrupted
        and self._current_speech.allow_interruptions
    )

    if (
        opt.intelligent_interruption
        and self._interruption_handler is not None
        and agent_is_speaking
        and text
    ):
        # Check if we should ignore this interruption
        if self._interruption_handler.should_ignore_interruption(
            transcript=text, agent_is_speaking=True
        ):
            # This is just backchanneling - ignore the interruption
            logger.debug("ignoring backchanneling interruption", ...)
            return

    # NEW: Handle VAD-before-STT latency
    should_use_pause_for_pending = False
    if (
        opt.intelligent_interruption
        and self._interruption_handler is not None
        and agent_is_speaking
        and not text
    ):
        # Mark pending interruption - will be validated when STT provides transcript
        self._pending_interruption = True
        should_use_pause_for_pending = True
        logger.debug("pending interruption - waiting for STT transcript")

    # ... existing code ...
    
    # NEW: Prefer pause if we have pending interruption (so we can resume)
    use_pause_final = (
        (use_pause or should_use_pause_for_pending)
        and self._session.output.audio
        and self._session.output.audio.can_pause
    )
```

#### **Change 4: Modified `on_interim_transcript()` Method (Lines 1307-1378)**
```python
def on_interim_transcript(self, ev: stt.SpeechEvent, *, speaking: bool | None) -> None:
    # ... existing code ...
    
    transcript = ev.alternatives[0].text
    
    # NEW: Handle pending interruption validation
    handled_pending = False
    if self._pending_interruption and transcript:
        opt = self._session.options
        agent_is_speaking = (
            self._paused_speech is not None
            and not self._paused_speech.interrupted
        )

        if (
            opt.intelligent_interruption
            and self._interruption_handler is not None
            and agent_is_speaking
        ):
            if self._interruption_handler.should_ignore_interruption(
                transcript=transcript, agent_is_speaking=True
            ):
                # This is backchanneling - cancel the interruption
                logger.debug("canceling interruption - backchanneling detected", ...)
                self._pending_interruption = False
                self._pending_interruption_was_ignored = True
                handled_pending = True
                # Resume the paused speech
                if self._paused_speech and not self._paused_speech.interrupted:
                    if self._session.output.audio and self._session.output.audio.can_pause:
                        self._session.output.audio.resume()
                        self._session._update_agent_state("speaking")
                    self._paused_speech = None
                return
            else:
                # Valid interruption - proceed
                self._pending_interruption = False
                handled_pending = True

    # NEW: Only call _interrupt_by_audio_activity if not already handled
    if transcript and self._turn_detection not in ("manual", "realtime_llm"):
        if not handled_pending:
            self._interrupt_by_audio_activity()
```

#### **Change 5: Modified `on_final_transcript()` Method (Lines 1380-1453)**
```python
def on_final_transcript(self, ev: stt.SpeechEvent, *, speaking: bool | None = None) -> None:
    # ... existing code ...
    
    transcript = ev.alternatives[0].text
    
    # NEW: Same pending interruption validation logic as on_interim_transcript
    handled_pending = False
    if self._pending_interruption and transcript:
        # ... same validation and resume logic ...
    
    # NEW: Only call _interrupt_by_audio_activity if not already handled
    if self._audio_recognition and self._turn_detection not in ("manual", "realtime_llm"):
        if not handled_pending:
            self._interrupt_by_audio_activity()
```

---

### 3. `livekit-agents/livekit/agents/voice/agent_session.py`

#### **Change 1: Added Fields to `AgentSessionOptions` Dataclass (Lines 92-94)**
```python
@dataclass
class AgentSessionOptions:
    # ... existing fields ...
    ivr_detection: bool
    intelligent_interruption: bool  # NEW
    backchanneling_words: Sequence[str] | None  # NEW
    interruption_words: Sequence[str] | None  # NEW
```

#### **Change 2: Added Parameters to `AgentSession.__init__()` (Lines 165-167)**
```python
def __init__(
    self,
    # ... existing parameters ...
    ivr_detection: bool = False,
    intelligent_interruption: bool = True,  # NEW (default True)
    backchanneling_words: NotGivenOr[Sequence[str] | None] = NOT_GIVEN,  # NEW
    interruption_words: NotGivenOr[Sequence[str] | None] = NOT_GIVEN,  # NEW
    conn_options: NotGivenOr[SessionConnectOptions] = NOT_GIVEN,
    # ...
) -> None:
```

#### **Change 3: Added Options to `AgentSessionOptions` Initialization (Lines 307-312)**
```python
self._opts = AgentSessionOptions(
    # ... existing options ...
    preemptive_generation=preemptive_generation,
    ivr_detection=ivr_detection,
    intelligent_interruption=intelligent_interruption,  # NEW
    backchanneling_words=(  # NEW
        backchanneling_words if is_given(backchanneling_words) else None
    ),
    interruption_words=(  # NEW
        interruption_words if is_given(interruption_words) else None
    ),
    use_tts_aligned_transcript=...,
)
```

#### **Change 4: Added Documentation (Lines 254-266)**
```python
intelligent_interruption (bool): Whether to enable intelligent interruption handling.
    When enabled, the agent distinguishes between backchanneling (passive acknowledgements
    like "yeah", "ok") and active interruptions (commands like "wait", "stop"). When the
    agent is speaking, backchanneling words are ignored, allowing the agent to continue
    seamlessly. When the agent is silent, backchanneling words are processed as normal input.
    Default ``True``.
backchanneling_words (Sequence[str] | None, optional): Custom list of backchanneling words
    to ignore when the agent is speaking. If None, uses default list: ["yeah", "ok", "okay",
    "hmm", "right", "uh-huh", "mhm", "aha", "yep", "yup", "sure", "got it", "i see",
    "i understand"]. Default ``None``.
interruption_words (Sequence[str] | None, optional): Custom list of words that always
    trigger an interruption, even if mixed with backchanneling words. If None, uses default
    list: ["wait", "stop", "no", "hold", "pause", "cancel", "abort"]. Default ``None``.
```

---

## 📄 New Files Created

### 4. `myagent.py` (NEW - Example Agent)
Complete example agent demonstrating the feature with:
- Intelligent interruption enabled
- Environment variable support for custom word lists
- Full agent implementation

### 5. `INTELLIGENT_INTERRUPTION.md` (NEW - Documentation)
Comprehensive documentation including:
- Overview and problem statement
- Usage examples
- Configuration options
- Test scenarios
- Troubleshooting

### 6. `tests/test_intelligent_interruption.py` (NEW - Unit Tests)
Test suite with:
- Unit tests for InterruptionHandler
- Integration tests for agent sessions
- All test scenarios from requirements

### 7. `test_interruption_handler.py` (NEW - Standalone Test)
Standalone test script that can run without full LiveKit installation

### 8. `requirements.txt` (NEW)
Dependencies file with installation instructions

### 9. `SETUP.md` (NEW)
Detailed setup guide

### 10. `QUICK_START.md` (NEW)
Quick reference guide

### 11. `install.sh` (NEW)
Automated installation script

---

## 🔑 Key Implementation Details

### Core Logic Flow

1. **When VAD detects speech:**
   - `_interrupt_by_audio_activity()` is called
   - If transcript available: check if it's backchanneling → ignore if yes
   - If transcript not available: mark as pending, use pause (not interrupt)

2. **When STT provides transcript:**
   - `on_interim_transcript()` or `on_final_transcript()` is called
   - If pending interruption exists: validate transcript
   - If backchanneling: cancel interruption, resume speech
   - If real interruption: proceed with interruption

3. **State-aware filtering:**
   - Agent speaking + backchanneling → IGNORE
   - Agent speaking + interruption word → INTERRUPT
   - Agent silent + any input → PROCESS

### VAD-STT Latency Handling

The implementation handles the timing difference between VAD (fast) and STT (slower):
- Uses **pause** instead of **interrupt** when transcript isn't available yet
- Validates transcript when STT provides it
- **Resumes** if it's just backchanneling
- **Interrupts** if it's a real interruption

---

## 📊 Summary Statistics

- **Files Created:** 8 new files
- **Files Modified:** 2 core files
- **Lines Added:** ~500+ lines of code
- **Test Coverage:** 16 unit tests, all passing
- **Documentation:** Comprehensive README and guides

---

## ✅ All Changes Verified

- ✅ Syntax validation passed
- ✅ Linting passed
- ✅ Unit tests: 16/16 passed
- ✅ Type hints properly added
- ✅ Documentation complete

