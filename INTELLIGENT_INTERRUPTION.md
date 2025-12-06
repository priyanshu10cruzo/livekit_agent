# Intelligent Interruption Handling

## Overview

The Intelligent Interruption Handling feature allows LiveKit agents to distinguish between **backchanneling** (passive acknowledgements like "yeah", "ok", "hmm") and **active interruptions** (commands like "wait", "stop", "no") based on the agent's current state.

### The Problem

By default, LiveKit's Voice Activity Detection (VAD) is sensitive to all user speech. When an agent is explaining something important and the user says "yeah" or "ok" to indicate they're listening, the agent incorrectly interprets this as an interruption and stops speaking.

### The Solution

The intelligent interruption handler implements context-aware logic that:
- **Ignores backchanneling** when the agent is speaking (agent continues seamlessly)
- **Processes backchanneling** when the agent is silent (treats it as valid input)
- **Always interrupts** for active interruption words (like "wait", "stop", "no")
- **Handles mixed input** correctly (e.g., "yeah but wait" → interrupts because of "wait")

## How It Works

### Logic Matrix

| User Input | Agent State | Behavior |
|------------|-------------|----------|
| "Yeah / Ok / Hmm" | Speaking | **IGNORE**: Agent continues speaking without pausing |
| "Wait / Stop / No" | Speaking | **INTERRUPT**: Agent stops immediately |
| "Yeah / Ok / Hmm" | Silent | **RESPOND**: Agent processes as valid input |
| "Start / Hello" | Silent | **RESPOND**: Normal conversational behavior |

### Key Features

1. **Configurable Word Lists**: Define custom backchanneling and interruption words
2. **State-Based Filtering**: Only filters when agent is actively speaking
3. **Semantic Interruption Detection**: Detects interruption words even in mixed sentences
4. **VAD-STT Latency Handling**: Manages the delay between VAD (fast) and STT (slower) by using pause/resume when possible

## Usage

### Basic Usage

The feature is **enabled by default**. Simply create an `AgentSession`:

```python
from livekit.agents import AgentSession

session = AgentSession(
    stt="deepgram/nova-3",
    llm="openai/gpt-4.1-mini",
    tts="cartesia/sonic-2:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
    # Intelligent interruption is enabled by default
    intelligent_interruption=True,
)
```

### Custom Word Lists

You can customize the backchanneling and interruption words:

```python
session = AgentSession(
    stt="deepgram/nova-3",
    llm="openai/gpt-4.1-mini",
    tts="cartesia/sonic-2:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
    intelligent_interruption=True,
    # Custom backchanneling words
    backchanneling_words=["yeah", "ok", "sure", "got it", "i see"],
    # Custom interruption words
    interruption_words=["wait", "stop", "hold on", "pause"],
)
```

### Environment Variables

You can also configure words via environment variables:

```bash
# Comma-separated list of backchanneling words
export BACKCHANNELING_WORDS="yeah,ok,hmm,right,uh-huh"

# Comma-separated list of interruption words
export INTERRUPTION_WORDS="wait,stop,no,hold,pause"
```

Then in your code:

```python
import os

backchanneling_words = None
if os.getenv("BACKCHANNELING_WORDS"):
    backchanneling_words = [
        word.strip() for word in os.getenv("BACKCHANNELING_WORDS").split(",")
    ]

session = AgentSession(
    # ... other options ...
    backchanneling_words=backchanneling_words,
)
```

### Disabling the Feature

To disable intelligent interruption handling:

```python
session = AgentSession(
    # ... other options ...
    intelligent_interruption=False,
)
```

## Default Word Lists

### Default Backchanneling Words

These words are ignored when the agent is speaking:
- `yeah`
- `ok`
- `okay`
- `hmm`
- `right`
- `uh-huh`
- `uh huh`
- `mhm`
- `mm-hmm`
- `aha`
- `yep`
- `yup`
- `sure`
- `got it`
- `i see`
- `i understand`

### Default Interruption Words

These words always trigger an interruption:
- `wait`
- `stop`
- `no`
- `hold`
- `pause`
- `cancel`
- `abort`

## Example Scenarios

### Scenario 1: The Long Explanation

**Context**: Agent is reading a long paragraph about history.

**User Action**: User says "Okay... yeah... uh-huh" while Agent is talking.

**Result**: ✅ Agent audio does not break. It ignores the user input completely and continues speaking.

### Scenario 2: The Passive Affirmation

**Context**: Agent asks "Are you ready?" and goes silent.

**User Action**: User says "Yeah."

**Result**: ✅ Agent processes "Yeah" as an answer and proceeds (e.g., "Okay, starting now").

### Scenario 3: The Correction

**Context**: Agent is counting "One, two, three..."

**User Action**: User says "No stop."

**Result**: ✅ Agent cuts off immediately.

### Scenario 4: The Mixed Input

**Context**: Agent is speaking.

**User Action**: User says "Yeah okay but wait."

**Result**: ✅ Agent stops (because "but wait" contains the interruption word "wait").

## Technical Details

### Implementation

The intelligent interruption handler is implemented as a logic layer within the agent's event loop:

1. **VAD Detection**: When VAD detects user speech, it triggers `_interrupt_by_audio_activity()`
2. **State Check**: The handler checks if the agent is currently speaking
3. **Transcript Analysis**: If STT transcript is available, it analyzes the content
4. **Decision**: Based on agent state and transcript content, it decides to ignore or process the interruption
5. **VAD-STT Latency**: If transcript isn't available yet (VAD is faster), it uses pause/resume so it can cancel if it's just backchanneling

### VAD-STT Latency Handling

Since VAD (Voice Activity Detection) is faster than STT (Speech-to-Text), there's a timing issue:
- VAD detects speech → triggers interruption
- STT provides transcript → validates if it's backchanneling

The handler addresses this by:
- Using **pause** (instead of interrupt) when transcript isn't available yet
- Validating the transcript when STT provides it
- **Resuming** if it's just backchanneling
- **Interrupting** if it's a real interruption

### Performance

The solution is designed to be real-time with minimal latency:
- Word matching uses efficient regex patterns
- State checks are O(1) operations
- No external API calls or network requests
- All processing happens in-memory

## Testing

### Running the Example Agent

```bash
# Set up environment variables (optional)
export OPENAI_API_KEY="your-key"
export DEEPGRAM_API_KEY="your-key"
export CARTESIA_API_KEY="your-key"

# Run the agent
python myagent.py dev
```

### Test Cases

To verify the implementation, test these scenarios:

1. **Backchanneling While Speaking**: 
   - Start agent speaking
   - Say "yeah" or "ok"
   - Agent should continue without pausing

2. **Backchanneling While Silent**:
   - Wait for agent to finish
   - Say "yeah"
   - Agent should respond to "yeah"

3. **Interruption While Speaking**:
   - Start agent speaking
   - Say "stop" or "wait"
   - Agent should interrupt immediately

4. **Mixed Input**:
   - Start agent speaking
   - Say "yeah but wait"
   - Agent should interrupt (because of "wait")

## Configuration Options

### AgentSessionOptions

The following options are available in `AgentSession`:

- `intelligent_interruption: bool = True` - Enable/disable intelligent interruption
- `backchanneling_words: Sequence[str] | None = None` - Custom backchanneling words
- `interruption_words: Sequence[str] | None = None` - Custom interruption words

## Troubleshooting

### Agent Still Interrupts on "Yeah"

1. Check that `intelligent_interruption=True` (it's enabled by default)
2. Verify the agent is actually in "speaking" state when you say "yeah"
3. Check logs for debug messages about interruption handling
4. Ensure STT is providing transcripts correctly

### Agent Doesn't Respond to "Yeah" When Silent

This is expected behavior! When the agent is silent, backchanneling words are treated as valid input. If you want different behavior, you may need to customize the word lists or add additional logic in your agent's `on_user_speech` handler.

### Performance Issues

The intelligent interruption handler is designed to be lightweight. If you experience performance issues:
1. Check that you're not using extremely long word lists
2. Verify regex patterns are working correctly
3. Check for any blocking operations in your agent code

## Code Structure

The implementation consists of:

- `livekit-agents/livekit/agents/voice/interruption_handler.py` - Core interruption logic
- `livekit-agents/livekit/agents/voice/agent_activity.py` - Integration with agent activity
- `livekit-agents/livekit/agents/voice/agent_session.py` - Configuration options

## Contributing

When contributing to this feature:

1. Maintain backward compatibility (feature is opt-in via `intelligent_interruption=True`)
2. Keep word lists configurable
3. Ensure real-time performance
4. Add tests for new scenarios
5. Update this documentation

## License

This feature is part of the LiveKit Agents framework and follows the same license.


