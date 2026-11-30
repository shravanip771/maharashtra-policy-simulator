# maharashtra-policy-simulator
AI-powered policy simulation using synthetic citizen personas to analyze government scheme outcomes across Maharashtra.

## Prerequisites & Python Environment Setup

Before starting the application for the first time or in a fresh workspace:

1. **Python Prerequisite**: Ensure **Python 3.12** is installed.
2. **Create a Virtual Environment**:
   ```powershell
   python -m venv .venv
   ```
3. **Activate the Virtual Environment (PowerShell)**:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
4. **Install Python Dependencies**:
   ```powershell
   python -m pip install -r requirements.txt
   ```
5. **Start the Project**:
   ```powershell
   .\start_project.ps1
   ```

## Quickstart (Local Development)

To start both frontend and backend after restarting your laptop:

1. Open PowerShell in the project root (`maharashtra-policy-simulator`).
2. Run the startup script:
   ```powershell
   .\start_project.ps1
   ```
3. Both servers will launch automatically in separate PowerShell windows:
   - **Frontend UI**: [http://localhost:5173](http://localhost:5173)
   - **Backend API**: [http://127.0.0.1:8000](http://127.0.0.1:8000) (Swagger Docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs))
4. Open [http://localhost:5173](http://localhost:5173) in your browser.

### How to Stop the Servers
- Close the opened PowerShell windows for the Backend and Frontend, or
- Press `Ctrl + C` in each server's window.
