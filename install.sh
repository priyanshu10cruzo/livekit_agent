#!/bin/bash
# Installation script for Intelligent Interruption Agent

set -e  # Exit on error

echo " Setting up Intelligent Interruption Agent..."
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo " Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "  Upgrading pip, setuptools, and wheel..."
pip install --upgrade pip setuptools wheel

# Install python-dotenv
echo "Installing python-dotenv..."
pip install python-dotenv>=1.0.1

# Install workspace packages
echo " Installing LiveKit Agents from workspace..."
if [ -d "livekit-agents" ]; then
    pip install -e ./livekit-agents
    echo "  ✓ livekit-agents installed"
else
    echo "  ⚠️  livekit-agents directory not found, skipping..."
fi

# Install required plugins
echo "🔌 Installing LiveKit plugins from workspace..."

plugins=(
    "livekit-plugins-openai"
    "livekit-plugins-deepgram"
    "livekit-plugins-cartesia"
    "livekit-plugins-silero"
    "livekit-plugins-turn-detector"
)

for plugin in "${plugins[@]}"; do
    plugin_path="livekit-plugins/${plugin}"
    if [ -d "$plugin_path" ]; then
        pip install -e "./$plugin_path"
        echo "  ✓ $plugin installed"
    else
        echo "  ⚠️  $plugin_path not found, skipping..."
    fi
done

echo ""
echo " Installation complete!"
echo ""
echo " Next steps:"
echo "  1. Create a .env file with your API keys (see SETUP.md)"
echo "  2. Activate the virtual environment: source venv/bin/activate"
echo "  3. Run the agent: python myagent.py dev"
echo ""


