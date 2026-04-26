@echo off
cd /d "%~dp0"

if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat

pip install -r requirements.txt -q

echo Starting app...
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
