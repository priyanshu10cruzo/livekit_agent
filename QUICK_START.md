# Quick Start Guide

## ✅ Virtual Environment Created

A virtual environment has been created at `./venv`

## 🚀 Quick Setup

### Option 1: Use the Installation Script (Recommended)

```bash
./install.sh
```

This will:
- Activate the virtual environment
- Install all required dependencies
- Set up workspace packages

### Option 2: Manual Installation

```bash
# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -e ./livekit-agents
pip install -e ./livekit-plugins/livekit-plugins-openai
pip install -e ./livekit-plugins/livekit-plugins-deepgram
pip install -e ./livekit-plugins/livekit-plugins-cartesia
pip install -e ./livekit-plugins/livekit-plugins-silero
pip install -e ./livekit-plugins/livekit-plugins-turn-detector
pip install python-dotenv
```

## 📝 Configuration

Create a `.env` file:

```bash
cp .env.example .env  # If you have an example file
# Or create manually:
```

Add your API keys to `.env`:
```
LIVEKIT_URL=wss://your-server.com
LIVEKIT_API_KEY=your-key
LIVEKIT_API_SECRET=your-secret
OPENAI_API_KEY=your-key
DEEPGRAM_API_KEY=your-key
CARTESIA_API_KEY=your-key
```

## 🧪 Test the Installation

```bash
# Activate virtual environment
source venv/bin/activate

# Test interruption handler
python3 test_interruption_handler.py

# Should see: 🎉 All tests passed!
```

## 🎯 Run the Agent

```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Run in development mode
python myagent.py dev

# Or run in console mode for local testing
python myagent.py console
```

## 📚 Files Created

- ✅ `venv/` - Virtual environment
- ✅ `requirements.txt` - Python dependencies
- ✅ `SETUP.md` - Detailed setup instructions
- ✅ `install.sh` - Automated installation script
- ✅ `QUICK_START.md` - This file

## 🔍 Verify Installation

```bash
source venv/bin/activate
python3 -c "import livekit.agents; print('✓ LiveKit Agents installed')"
```

## ❓ Need Help?

See `SETUP.md` for detailed instructions and troubleshooting.


