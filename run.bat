@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Setting up for the first time...
    python -m venv .venv
    .venv\Scripts\python.exe -m pip install --use-feature=truststore -r requirements.txt
)
.venv\Scripts\python.exe -m streamlit run app.py
