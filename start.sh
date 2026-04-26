#!/bin/bash
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

pip install -r requirements.txt -q

echo "Starting app..."
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
