#!/bin/bash

# SQLite NL Query UI Launcher
echo "🚀 Starting SQLite NL Query Interface..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    exit 1
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Check for API key
if [ -z "$OPENROUTER_API_KEY" ]; then
    if [ -f ".env" ]; then
        echo "📄 Loading configuration from .env file..."
        export $(grep -v '^#' .env | xargs)
    else
        echo "⚠️  Warning: OPENROUTER_API_KEY not found!"
        echo "   Please set it using one of these methods:"
        echo ""
        echo "   Method 1 - Environment variable:"
        echo "   export OPENROUTER_API_KEY='your-api-key'"
        echo ""
        echo "   Method 2 - Create .env file:"
        echo "   cp .env.example .env"
        echo "   # Then edit .env with your API key"
        echo ""
        echo "   Get your API key from: https://openrouter.ai/"
        echo ""
    fi
fi

# Start Streamlit app
echo "🌐 Starting Streamlit interface..."
echo "   Open your browser to: http://localhost:8501"
echo ""
streamlit run streamlit_app.py --server.headless true --server.address 0.0.0.0