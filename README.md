# Agent-V1 Social Automation

This project is a FastAPI-based automation agent for Facebook, integrated with n8n and controlled via a Streamlit dashboard.

## Features
- **FastAPI Server**: Handles scraping and interaction logic using Playwright.
- **Streamlit Dashboard**: Provides a user-friendly interface to control the agent (`ui.py`).
- **Ngrok Integration**: Automatically exposes the local API to the internet for n8n webhooks.
- **Automation**: Scrapes profiles and posts, extracts comments, and replies automatically.

## Prerequisites
- Windows OS (recommended for this setup)
- Python 3.8+
- [Ngrok](https://ngrok.com/) (Automatically handled by the start script if installed)

## Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/Motasaith/FB_AUTO.git
    cd FB_AUTO
    ```

2.  **Create and Activate Virtual Environment**:
    ```bash
    python -m venv venv
    .\venv\Scripts\activate
    ```

3.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    playwright install
    ```

4.  **Setup Ngrok**:
    Ensure `ngrok` is installed and authenticated on your system.
    ```bash
    winget install Ngrok.Ngrok
    ngrok config add-authtoken <YOUR_TOKEN>
    ```

5.  **Cookies**:
    Place your `fb_cookies.json` file in the root directory. (This file is ignored by git for security).

## Usage

### 1. Start the Server & Tunnel
Double-click `start_server.bat`. 
This will:
- Launch Ngrok in a new window (tunneling port 8000).
- Start the FastAPI server.
- Print the public Ngrok URL in the terminal.

### 2. Open the Dashboard
Double-click `start_dashboard.bat`.
This will launch the Streamlit interface where you can input Facebook URLs and trigger the agent.

## Project Structure
- `main.py`: The FastAPI backend.
- `browser_manager.py`: Handles browser interactions via Playwright.
- `dashboard/ui.py`: The Streamlit frontend.
- `start_server.bat`: Launcher for Backend + Ngrok.
- `start_dashboard.bat`: Launcher for Frontend.

## License
[MIT](LICENSE)
