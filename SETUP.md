# Setup and Installation Guide

## Prerequisites

- **Python 3.7 or higher** - [Download](https://www.python.org/downloads/)
- **pip** - Usually comes with Python (verify with `pip --version`)

## Step-by-Step Installation

### 1. Clone or Download the Repository

```bash
git clone <repository-url>
cd Chess-Game-Computer-Networks
```

### 2. Create a Virtual Environment (Recommended)

**On Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install `python-chess` which is required for chess move validation.

### 4. Verify Installation

```bash
python -c "import chess; print('python-chess installed successfully')"
```

## Running the Application

### Terminal 1 - Start the Server

```bash
python chess_server.py
```

Expected output:
```
Chess server listening on 127.0.0.1:65432
```

### Terminal 2+ - Start Clients

```bash
python chess_gui_client.py
```

A window will appear asking whether to Play or Spectate.

- **First Client**: Choose "P" to play as White
- **Second Client**: Choose "P" to play as Black (automatically matched)
- **Additional Clients**: Choose "S" to spectate

## Network Configuration

### For Local Testing (Default)
No changes needed. Clients and server communicate via localhost.

### For Network Play
1. Identify the server machine's IP address
2. Edit both files and change `HOST`:

**chess_server.py:**
```python
HOST = "0.0.0.0"  # Listen on all interfaces
PORT = 65432
```

**chess_gui_client.py:**
```python
HOST = "YOUR_SERVER_IP"  # e.g., "192.168.1.100"
PORT = 65432
```

3. Make sure firewall allows port 65432

## Troubleshooting

### ModuleNotFoundError: No module named 'chess'
```bash
pip install --upgrade python-chess
```

### Port Already in Use
Port 65432 is in use by another process. Either:
- Close the other application
- Change PORT in both files to an available port (e.g., 5432)

### Can't Connect to Server
- Verify server is running
- Check HOST/PORT settings match in client
- Check firewall settings

### GUI Not Appearing
- Ensure you're using the correct Python (not just `python` if you're on macOS)
- Try: `python3 chess_gui_client.py`

## Deactivating Virtual Environment

When done, deactivate the virtual environment:

```bash
deactivate
```

## Recommended IDE Setup

### VS Code
1. Install Python extension (ms-python.python)
2. Open the project folder
3. Press `Ctrl+`` to open terminal
4. Create virtual environment and install dependencies as above

### PyCharm
1. Create new project
2. Interpreter → Add → Existing Environment
3. Point to the venv Python
4. Install requirements from the IDE

## System Requirements

- **Minimum RAM**: 256MB
- **Disk Space**: ~50MB (including Python and dependencies)
- **Network**: Local network connection or internet for network play

## Testing Locally

Quick test with 2 clients on same machine:

1. Terminal 1: `python chess_server.py`
2. Terminal 2: `python chess_gui_client.py` → Choose "P"
3. Terminal 3: `python chess_gui_client.py` → Choose "P"
4. Play moves in the GUI windows

## Performance Notes

- Server can handle multiple concurrent games
- Recommended max ~20 concurrent connections
- Each move is validated server-side
- Board updates sent via FEN notation (lightweight)
