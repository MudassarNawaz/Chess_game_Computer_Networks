# Network Chess Game

A multiplayer chess game built with Python that allows players to compete remotely over a network connection. Features a server-client architecture with support for player matchmaking and spectator mode.

## Project Overview

This project is part of a Computer Networks course and demonstrates network programming concepts including:
- **Socket Programming**: TCP/IP communication between server and clients
- **Multithreading**: Concurrent client handling on the server
- **Protocol Design**: Custom message protocol for game state synchronization
- **Board Logic**: Integration with the `python-chess` library for move validation

## Features

### For Players
- **Real-time Multiplayer**: Play chess against an opponent over the network
- **Automatic Matchmaking**: First player starts waiting, second player automatically joins
- **Chess Rules Enforcement**: Automatic validation of moves using `python-chess`
- **Move Notifications**: Immediate feedback on move validity
- **Chat System**: Send messages to opponents and spectators during games
- **Game State Synchronization**: Board updates via FEN notation

### For Spectators
- **Live Game Viewing**: Watch ongoing games without playing
- **Spectator Limit**: Maximum 5 spectators per game to prevent resource overload
- **Real-time Updates**: See all moves and game events as they happen

### Game End Conditions
- Checkmate
- Stalemate
- Insufficient Material
- 75-move Rule
- Fivefold Repetition
- Player Disconnection

## Architecture

### Components

1. **chess_server.py** - Game Server
   - Manages multiple concurrent games
   - Handles player matchmaking
   - Validates moves server-side
   - Broadcasts game state updates
   - Manages spectator connections

2. **chess_gui_client.py** - Client GUI
   - Built with Tkinter for cross-platform compatibility
   - Interactive chessboard with piece selection
   - Real-time game status display
   - Chat interface
   - Move history logging

## Requirements

- Python 3.7+
- `python-chess` library for board logic and move validation

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Chess-Game-Computer-Networks
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Starting the Server

```bash
python chess_server.py
```

The server will start listening on `127.0.0.1:65432` (localhost, port 65432).

**Output:**
```
Chess server listening on 127.0.0.1:65432
```

### Starting Clients

In separate terminal windows, run the client:

```bash
python chess_gui_client.py
```

**First Client:**
- A dialog will appear asking: "Play (P) or Spectate (S)?"
- Select **P** to play
- You will be assigned as **White** and placed in the waiting queue

**Second Client:**
- Select **P** to play
- You will be automatically matched with the first player as **Black**
- Game starts immediately

**Additional Clients:**
- Select **S** to spectate
- Choose a game ID from the active games list
- Watch the game in real-time

## Protocol

The client-server communication uses a simple text-based protocol:

### Server → Client Messages

- `Welcome! Play (P) or Spectate (S)?` - Initial prompt
- `INFO:<message>` - Information messages (game status, alerts)
- `BOARD:<fen>` - Board state in FEN notation
- `TURN:<color>` - Whose turn it is (white/black)
- `YOUR_TURN:` - Notification that it's your turn
- `INVALID_MOVE:<reason>` - Move rejection reason
- `CHAT:<sender>: <message>` - Chat message
- `GAME_OVER:<result>` - Game end notification

### Client → Server Messages

- `P` or `S` - Play or Spectate choice
- `MOVE:<uci>` - Move in UCI format (e.g., `e2e4`)
- `CHAT:<message>` - Chat message
- `QUIT` - Disconnect from game

## Game Flow

1. Player 1 connects, chooses to Play → Assigned White, enters waiting queue
2. Player 2 connects, chooses to Play → Automatically matched with Player 1, assigned Black
3. Server broadcasts initial board state and turn to both players
4. Players take turns making moves in UCI format
5. Server validates each move, updates board state, broadcasts updates
6. Game continues until a win/draw condition is met
7. Server sends `GAME_OVER` message with result
8. Players can disconnect or start new games

## Code Structure

### chess_server.py

- `generate_game_id()` - Creates unique 8-character game IDs
- `broadcast()` - Sends message to all players and spectators in a game
- `handle_client()` - Main handler for each connected client (runs in separate thread)
- `start_server()` - Initializes and starts the server

### chess_gui_client.py

- `ChessGUI` class - Main GUI application
  - `connect_to_server()` - Establishes server connection
  - `receive_messages_from_server()` - Listening thread for server messages
  - `process_message_queue()` - Processes incoming messages in GUI thread
  - `handle_server_message()` - Parses and handles different message types
  - `draw_board()` - Renders the chessboard with pieces
  - `on_square_click()` - Handles player move input
  - `send_to_server()` - Sends messages to server

## Configuration

To change server host/port, edit the constants in both files:

**chess_server.py:**
```python
HOST = "127.0.0.1"  # Change to "0.0.0.0" for external access
PORT = 65432
```

**chess_gui_client.py:**
```python
HOST = "127.0.0.1"  # Server hostname/IP
PORT = 65432
```

## Notes

- **Local Testing**: Configured for localhost (127.0.0.1) by default. For network play, change HOST to the server's IP address.
- **Move Format**: All moves use UCI (Universal Chess Interface) notation (e.g., `e2e4`, `e7e8q`)
- **Pawn Promotion**: Currently auto-promotes to Queen. Can be modified for user selection.
- **Thread Safety**: Uses `threading.Lock()` to protect shared resources (`active_games`, `waiting_players`)

## Future Enhancements

- Player authentication and accounts
- Elo rating system
- Game replay/history
- Time controls
- Opening book
- Endgame tablebase
- Mobile client
- Web interface

## Troubleshooting

### Connection Refused Error
- Ensure the server is running before starting clients
- Check that port 65432 is not blocked by firewall

### Invalid Move Error
- Verify move is in correct UCI format (e.g., `e2e4`, not `e2 e4`)
- Ensure it's your turn and the move is legal in chess

### Spectator Limit Reached
- Maximum of 5 spectators per game. Try watching a different game.

### Opponent Disconnected
- If opponent loses connection, the game ends and you're disconnected
- You can start a new game by reconnecting

## License

This project is part of a Computer Networks course assignment.

## Author

Developed as a Computer Networks course project.

## Acknowledgments

- [python-chess](https://python-chess.readthedocs.io/) - Excellent chess library for move validation and board management
- Built with Python's `tkinter` for cross-platform GUI support
