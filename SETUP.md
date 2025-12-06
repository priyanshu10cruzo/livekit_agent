# Setup Guide for Intelligent Interruption Agent

## Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

## Virtual Environment Setup

### 1. Create Virtual Environment

```bash
python3 -m venv venv
```

### 2. Activate Virtual Environment

**On macOS/Linux:**
```bash
source venv/bin/activate
```

**On Windows:**
```bash
venv\Scripts\activate
```

### 3. Upgrade pip, setuptools, and wheel

```bash
pip install --upgrade pip setuptools wheel
```

## Installation Options

### Option 1: Install from Workspace (Recommended for Development)

This installs the local packages with your intelligent interruption changes:

```bash
# Install core agents framework
pip install -e ./livekit-agents

# Install required plugins
pip install -e ./livekit-plugins/livekit-plugins-openai
pip install -e ./livekit-plugins/livekit-plugins-deepgram
pip install -e ./livekit-plugins/livekit-plugins-cartesia
pip install -e ./livekit-plugins/livekit-plugins-silero
pip install -e ./livekit-plugins/livekit-plugins-turn-detector

# Install other dependencies
pip install python-dotenv>=1.0.1
```

### Option 2: Install from PyPI (For Testing Without Local Changes)

This installs published packages from PyPI:

```bash
pip install -r requirements.txt
```

Note: This won't include your local intelligent interruption changes unless they're published.

### Option 3: Using uv (If Available)

If you have `uv` installed:

```bash
uv pip install -e ./livekit-agents
uv pip install -e ./livekit-plugins/livekit-plugins-openai
uv pip install -e ./livekit-plugins/livekit-plugins-deepgram
uv pip install -e ./livekit-plugins/livekit-plugins-cartesia
uv pip install -e ./livekit-plugins/livekit-plugins-silero
uv pip install -e ./livekit-plugins/livekit-plugins-turn-detector
uv pip install python-dotenv
```

## Environment Variables

Create a `.env` file in the project root with your API keys:

```bash
# LiveKit Server Configuration
LIVEKIT_URL=wss://your-livekit-server.com
LIVEKIT_API_KEY=your-api-key
LIVEKIT_API_SECRET=your-api-secret

# OpenAI (for LLM)
OPENAI_API_KEY=your-openai-key

# Deepgram (for STT)
DEEPGRAM_API_KEY=your-deepgram-key

# Cartesia (for TTS)
CARTESIA_API_KEY=your-cartesia-key

# Optional: Custom backchanneling words (comma-separated)
BACKCHANNELING_WORDS=yeah,ok,hmm,right,uh-huh

# Optional: Custom interruption words (comma-separated)
INTERRUPTION_WORDS=wait,stop,no,hold,pause
```

## Verify Installation

Test that everything is installed correctly:

```bash
python3 -c "from livekit.agents.voice.interruption_handler import InterruptionHandler; print('✓ Installation successful!')"
```

## Running the Agent

### Development Mode (with hot reload)

```bash
python myagent.py dev
```

### Console Mode (for local testing)

```bash
python myagent.py console
```

### Production Mode

```bash
python myagent.py start
```

## Troubleshooting

### Import Errors

If you get import errors, make sure:
1. Virtual environment is activated
2. Packages are installed in development mode (`-e` flag)
3. Python path includes the project directory

### Missing Dependencies

If you see missing module errors:
```bash
pip install -e ./livekit-agents
pip install -e ./livekit-plugins/livekit-plugins-<plugin-name>
```

### API Key Issues

Make sure your `.env` file is in the project root and contains all required API keys.

## Testing

Run the unit tests:

```bash
python3 test_interruption_handler.py
```

This will verify that the intelligent interruption handler is working correctly.


