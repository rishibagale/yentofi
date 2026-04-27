#!/bin/bash
echo "--- Yentofi Installer ---"

# Check if Python is installed
if ! command -v python3 &> /dev/null
then
    echo "Error: Python 3 is not installed. Please install it."
    exit
fi

# Install dependencies
echo "Installing dependencies..."
pip3 install -r requirements.txt

# Create .env if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
fi

echo "Setup complete!"
echo "To start the Mobile-Friendly UI, run:"
echo "streamlit run app.py"
