#!/bin/bash
# Activation script for SecurePassFS development

echo "🔐 SecurePassFS Development Environment"
echo "======================================"

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "✓ Virtual environment activated"
else
    echo "❌ Virtual environment not found!"
    echo "Run: python3 -m venv venv"
    exit 1
fi

# Check if installed
if command -v securepassfs &> /dev/null; then
    echo "✓ SecurePassFS is installed"
    echo ""
    echo "Available commands:"
    echo "  securepassfs init <image> --size <size>"
    echo "  securepassfs info <image>"
    echo ""
    echo "Run tests:"
    echo "  pytest tests/ -v"
    echo ""
    echo "Deactivate:"
    echo "  deactivate"
else
    echo "⚠  SecurePassFS not installed"
    echo "Run: pip install -e ."
fi

# Start a new shell with the virtual environment activated
exec bash
