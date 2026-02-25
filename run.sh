#!/bin/bash

# check if python3 exists
if ! command -v python3 &> /dev/null
then
    echo "Python3 could not be found"
    exit
fi

# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Run server
echo "Starting server..."
uvicorn app.main:app --reload
