#!/usr/bin/env pwsh
# run.ps1 - convenience script to activate venv, install deps if missing, and start Streamlit
try {
    if (Test-Path -Path .venv) {
        Write-Host "Activating existing virtual environment..."
        & .\.venv\Scripts\Activate.ps1
    } else {
        Write-Host "Virtual environment not found. Creating .venv and installing dependencies..."
        python -m venv .venv
        & .\.venv\Scripts\Activate.ps1
        python -m pip install --upgrade pip
        pip install -r requirements.txt
    }

    Write-Host "Starting Streamlit..."
    streamlit run app.py
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
    exit 1
}
