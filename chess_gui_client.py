import tkinter as tk
from tkinter import simpledialog, scrolledtext, messagebox
import socket
import threading
import chess  # For board logic and FEN parsing
import queue  # For thread-safe communication

HOST = "127.0.0.1"
PORT = 65432

# --- GUI Constants ---
SQUARE_SIZE = 60
BOARD_COLORS = ("#DDB88C", "#A66D4F")  # Light and dark square colors (Tan/Brown)
PIECE_COLORS = {"white": "white", "black": "black"}  # Colors for piece text
HIGHLIGHT_COLOR = "#FFD700"  # Gold for selected piece/valid moves
FONT_PIECES = ("Arial", 36)
FONT_INFO = ("Arial", 12)

UNICODE_PIECES ={
    "P": "♙",
    "N": "♘",
    "B": "♗",
    "R": "♖",
    "Q": "♕",
    "K": "♔",
    "p": "♟",
    "n": "♞",
    "b": "♝",
    "r": "♜",
    "q": "♛",
    "k": "♚",
}


class ChessGUI:
    def __init__(self, master):
        self.master = master
        master.title("Network Chess Client")

        self.board = chess.Board()  # Internal python-chess board
        self.player_color = None  # Will be 'white' or 'black', or 'spectator'
        self.current_turn = None
        self.selected_square = None  # Stores (row, col) of selected piece
        self.game_id = None
        self.client_socket = None
        self.receive_thread = None
        self.stop_threads = False
        self.message_queue = queue.Queue()  # For messages from network thread to GUI

        # --- UI Elements ---
        # Top Frame for Info
        self.info_frame = tk.Frame(master)
        self.info_frame.pack(pady=5)

        self.status_label = tk.Label(
            self.info_frame, text="Connecting...", font=FONT_INFO
        )
        self.status_label.pack(side=tk.LEFT, padx=10)
        self.turn_label = tk.Label(self.info_frame, text="Turn: -", font=FONT_INFO)
        self.turn_label.pack(side=tk.LEFT, padx=10)
        self.color_label = tk.Label(self.info_frame, text="You are: -", font=FONT_INFO)
        self.color_label.pack(side=tk.LEFT, padx=10)

        # Chessboard Canvas
        self.canvas = tk.Canvas(master, width=8 * SQUARE_SIZE, height=8 * SQUARE_SIZE)
        self.canvas.pack(pady=10)
        self.canvas.bind("<Button-1>", self.on_square_click)

        # Chat and Log Area
        self.log_area = scrolledtext.ScrolledText(
            master, height=8, width=70, state=tk.DISABLED, font=FONT_INFO
        )
        self.log_area.pack(pady=5)

        self.chat_frame = tk.Frame(master)
        self.chat_frame.pack(pady=5, fill=tk.X, padx=10)

        self.chat_entry_label = tk.Label(self.chat_frame, text="Chat:", font=FONT_INFO)
        self.chat_entry_label.pack(side=tk.LEFT)
        self.chat_entry = tk.Entry(self.chat_frame, width=50, font=FONT_INFO)
        self.chat_entry.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
        self.chat_entry.bind("<Return>", self.send_chat_message_event)
        self.send_button = tk.Button(
            self.chat_frame, text="Send", command=self.send_chat_message, font=FONT_INFO
        )
        self.send_button.pack(side=tk.LEFT)

        self.draw_board()
        self.connect_to_server()
        self.master.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.process_message_queue()  # Start polling the queue

    def log_message(self, message):
        self.log_area.config(state=tk.NORMAL)
        self.log_area.insert(tk.END, message + "\n")
        self.log_area.see(tk.END)  # Scroll to the end
        self.log_area.config(state=tk.DISABLED)

    def connect_to_server(self):
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((HOST, PORT))
            self.log_message(f"Connected to server at {HOST}:{PORT}")
            self.status_label.config(text="Connected. Waiting for server...")

            self.stop_threads = False
            self.receive_thread = threading.Thread(
                target=self.receive_messages_from_server, daemon=True
            )
            self.receive_thread.start()

        except ConnectionRefusedError:
            self.log_message("Connection refused. Server might not be running.")
            self.status_label.config(text="Connection Refused.")
            messagebox.showerror(
                "Connection Error", "Could not connect to the server. Is it running?"
            )
            self.master.destroy()
        except Exception as e:
            self.log_message(f"Error connecting: {e}")
            self.status_label.config(text="Connection Error.")
            messagebox.showerror("Connection Error", f"An error occurred: {e}")
            self.master.destroy()

    def receive_messages_from_server(self):
        while not self.stop_threads:
            try:
                message = self.client_socket.recv(4096).decode()
                if not message:
                    self.log_message(
                        "Disconnected from server (received empty message)."
                    )
                    self.message_queue.put(("DISCONNECTED", ""))
                    break

                # Server might send multiple commands separated by newlines
                for line in message.strip().split("\n"):
                    if line:
                        self.message_queue.put(("SERVER_MSG", line))

            except ConnectionResetError:
                self.log_message("Connection to server was reset.")
                self.message_queue.put(("DISCONNECTED", ""))
                break
            except socket.error as e:
                if not self.stop_threads:
                    self.log_message(f"Socket error: {e}")
                self.message_queue.put(("DISCONNECTED", ""))
                break
            except Exception as e:
                if not self.stop_threads:
                    self.log_message(f"Error receiving data: {e}")
                # self.message_queue.put(("DISCONNECTED", "")) # Decide if any exception should stop
                break
        if not self.stop_threads:  # If loop exited unexpectedly
            self.log_message("Receive thread stopped unexpectedly.")
        else:
            self.log_message("Receive thread terminated normally.")

    def process_message_queue(self):
        """Process messages from the receive_thread in the GUI thread"""
        try:
            while True:  # Process all messages currently in queue
                msg_type, data = self.message_queue.get_nowait()
                if msg_type == "SERVER_MSG":
                    self.handle_server_message(data)
                elif msg_type == "DISCONNECTED":
                    self.handle_disconnect()
                    return  # Stop processing if disconnected
        except queue.Empty:
            pass  # No messages currently

        if not self.stop_threads:
            self.master.after(100, self.process_message_queue)  # Poll again after 100ms

    def handle_server_message(self, message):
        # self.log_message(f"[RAW SERVER] {message}") # For debugging
        if message.startswith("Welcome! Play (P) or Spectate (S)?"):
            choice = simpledialog.askstring(
                "Game Choice", message.split("!", 1)[1].strip(), parent=self.master
            )
            if choice and choice.upper() in ["P", "S"]:
                self.client_socket.sendall(choice.upper().encode())
                if choice.upper() == "S":
                    self.player_color = "spectator"
                    self.color_label.config(text="You are: Spectator")
            else:  # Default to play or handle invalid choice
                self.client_socket.sendall("P".encode())  # Default to Play
                self.log_message("Defaulted to Play mode.")

        elif message.startswith("INFO:You are White."):
            self.player_color = "white"
            self.color_label.config(text="You are: White")
            self.game_id = message.split("Game ID: ")[1].split(".")[0]
            self.log_message(
                f"Assigned White. Game ID: {self.game_id}. Waiting for opponent."
            )
            self.status_label.config(text=f"Game ID: {self.game_id} - Waiting...")

        elif message.startswith("INFO:You are Black."):
            self.player_color = "black"
            self.color_label.config(text="You are: Black")
            self.game_id = message.split("Game ID: ")[1].split(".")[0]
            self.log_message(f"Assigned Black. Game ID: {self.game_id}. Game starting!")
            self.status_label.config(text=f"Game ID: {self.game_id} - Game On!")

        elif message.startswith("INFO:Active Games:"):
            # This part is for spectators choosing a game
            self.log_message(message)  # Show the list
            spec_game_id = simpledialog.askstring(
                "Spectate Game",
                "Enter Game ID from the list above to spectate:",
                parent=self.master,
            )
            if spec_game_id:
                self.client_socket.sendall(spec_game_id.encode())
            else:
                self.log_message("No game ID entered for spectate. Disconnecting.")
                self.on_closing()  # Or handle more gracefully

        elif message.startswith("BOARD:"):
            fen = message.split(":", 1)[1]
            try:
                self.board = chess.Board(fen)
                self.draw_board()
            except Exception as e:
                self.log_message(f"Error parsing FEN: {fen} - {e}")

        elif message.startswith("TURN:"):
            self.current_turn = message.split(":")[1].lower()
            self.turn_label.config(text=f"Turn: {self.current_turn.capitalize()}")
            if self.current_turn == self.player_color:
                self.status_label.config(text="Your Turn!")
            elif self.player_color != "spectator":
                self.status_label.config(
                    text=f"Opponent's Turn ({self.current_turn.capitalize()})"
                )
            else:  # Spectator
                self.status_label.config(
                    text=f"Live Game - {self.current_turn.capitalize()}'s turn"
                )

        elif message.startswith("YOUR_TURN:"):  # Server signals it's our turn
            if self.player_color != "spectator":
                self.status_label.config(text="Your Turn! Select a piece.")

        elif message.startswith("INVALID_MOVE:"):
            reason = message.split(":", 1)[1]
            self.log_message(f"Server: {reason}")
            messagebox.showwarning("Invalid Move", reason, parent=self.master)
            self.selected_square = None  # Reset selection
            self.draw_board()  # Redraw to remove highlight

        elif message.startswith("CHAT:"):
            chat_content = message.split(":", 1)[1]
            self.log_message(
                f"{chat_content}"
            )  # CHAT already includes sender info from server

        elif message.startswith("GAME_OVER:"):
            result = message.split(":", 1)[1]
            self.log_message(f"--- GAME OVER ---")
            self.log_message(result)
            self.status_label.config(text="Game Over!")
            self.turn_label.config(text="-")
            messagebox.showinfo("Game Over", result, parent=self.master)
            # Optionally disable board clicks or offer new game
            self.canvas.unbind("<Button-1>")

        elif message.startswith("INFO:"):  # Generic info messages
            info_text = message.split(":", 1)[1]
            self.log_message(info_text)
            if "Opponent disconnected" in info_text:
                self.status_label.config(text="Opponent Disconnected. Game Over.")
                self.turn_label.config(text="-")
                self.canvas.unbind("<Button-1>")

    def draw_board(self):
        self.canvas.delete("all")  # Clear previous drawings
        for r in range(8):
            for c in range(8):
                x1, y1 = c * SQUARE_SIZE, r * SQUARE_SIZE
                x2, y2 = (c + 1) * SQUARE_SIZE, (r + 1) * SQUARE_SIZE
                color = BOARD_COLORS[(r + c) % 2]
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="")

                # Highlight selected square
                if self.selected_square == (r, c):
                    self.canvas.create_rectangle(
                        x1, y1, x2, y2, fill="", outline=HIGHLIGHT_COLOR, width=3
                    )

                # Get piece at this square (r,c) from the python-chess board
                # python-chess board is 0-indexed from bottom-left (A1 = (0,0))
                # GUI usually 0-indexed from top-left. Need to flip row for python-chess.
                square_index = chess.square(
                    c, 7 - r
                )  # chess.square(file_index, rank_index)
                piece = self.board.piece_at(square_index)

                if piece:
                    piece_symbol = UNICODE_PIECES.get(piece.symbol(), "?")
                    text_color = (
                        PIECE_COLORS["white"]
                        if piece.color == chess.WHITE
                        else PIECE_COLORS["black"]
                    )
                    self.canvas.create_text(
                        x1 + SQUARE_SIZE / 2,
                        y1 + SQUARE_SIZE / 2,
                        text=piece_symbol,
                        font=FONT_PIECES,
                        fill=text_color,
                    )

    def on_square_click(self, event):
        if self.player_color == "spectator" or self.current_turn != self.player_color:
            self.log_message("Not your turn or you are spectating.")
            return

        col = event.x // SQUARE_SIZE
        row = event.y // SQUARE_SIZE

        # If player color is black, the board is effectively viewed from black's perspective
        # but python-chess always uses standard A1=bottom-left
        # The drawing handles the visual flip if needed (though current one doesn't auto-flip)
        # For move logic, always convert to standard chess coordinates

        clicked_square_chess_coords = chess.square_name(
            chess.square(col, 7 - row)
        )  # e.g., "e2"

        if self.selected_square is None:
            # First click - select a piece
            square_index = chess.square(col, 7 - row)
            piece = self.board.piece_at(square_index)
            if piece and piece.color == (
                chess.WHITE if self.player_color == "white" else chess.BLACK
            ):
                self.selected_square = (row, col)
                self.log_message(f"Selected piece at {clicked_square_chess_coords}")
                self.draw_board()  # Redraw to highlight
            else:
                self.log_message("Invalid selection. Select one of your pieces.")
        else:
            # Second click - move the selected piece
            from_r, from_c = self.selected_square
            # Convert stored (row,col) to UCI
            from_square_uci = chess.square_name(chess.square(from_c, 7 - from_r))
            to_square_uci = clicked_square_chess_coords

            move_uci = from_square_uci + to_square_uci

            # Check for promotion (simplified: auto-queen)
            # A more complete version would ask the user
            piece_to_move = self.board.piece_at(chess.parse_square(from_square_uci))
            if piece_to_move and piece_to_move.piece_type == chess.PAWN:
                if (piece_to_move.color == chess.WHITE and (7 - row) == 7) or (
                    piece_to_move.color == chess.BLACK and (7 - row) == 0
                ):
                    move_uci += "q"  # Auto-promote to queen

            try:
                # Basic client-side check for visual feedback, server will re-validate
                move_obj = chess.Move.from_uci(move_uci)
                if self.board.is_legal(move_obj):
                    self.log_message(f"Attempting move: {move_uci}")
                    self.send_to_server(f"MOVE:{move_uci}")
                else:  # Should ideally not happen if selection logic is right
                    self.log_message(
                        f"Client-side check: Illegal move {move_uci}. Waiting for server confirmation/rejection."
                    )
                    # Still send, let server be the authority for now
                    # Or, for better UX, prevent sending if client *knows* it's illegal
                    # For this example, we'll send and let server reject.
                    # messagebox.showwarning("Illegal Move", "That move is not legal according to client.", parent=self.master)

            except (
                ValueError
            ):  # Invalid UCI string (e.g. trying to move to same square visually)
                self.log_message("Invalid move format generated.")

            self.selected_square = None  # Reset selection
            # Don't update board here; wait for server's BOARD: FEN update
            # self.draw_board() # Only redraw to remove selection highlight if move was invalid locally

    def send_chat_message_event(self, event):  # Bound to <Return>
        self.send_chat_message()

    def send_chat_message(self):
        message = self.chat_entry.get()
        if message and self.client_socket:
            self.send_to_server(f"CHAT:{message}")
            self.chat_entry.delete(0, tk.END)
            # self.log_message(f"You: {message}") # Server will echo it back with CHAT:You: ...

    def send_to_server(self, message):
        if self.client_socket and not self.stop_threads:
            try:
                self.client_socket.sendall(message.encode())
            except socket.error as e:
                self.log_message(f"Error sending message: {e}")
                self.handle_disconnect()
        else:
            self.log_message("Cannot send. Not connected or stopping.")

    def handle_disconnect(self):
        self.log_message("Disconnected from server.")
        self.status_label.config(text="Disconnected")
        if not self.stop_threads:  # If not already initiated by on_closing
            messagebox.showinfo(
                "Disconnected", "Lost connection to the server.", parent=self.master
            )
        self.on_closing(graceful_shutdown=True)  # Ensure resources are cleaned up

    def on_closing(self, graceful_shutdown=False):
        if not graceful_shutdown:  # If user clicks X
            if messagebox.askokcancel("Quit", "Do you want to quit?"):
                pass
            else:
                return  # Don't close

        self.log_message("Closing client...")
        self.stop_threads = True
        if self.client_socket:
            try:
                # Try to inform server (optional, server should handle abrupt disconnects)
                self.client_socket.sendall("QUIT".encode())
            except:
                pass  # Ignore errors if socket already closed
            finally:
                self.client_socket.close()
                self.client_socket = None

        # Wait for receive_thread to finish if it's running
        if self.receive_thread and self.receive_thread.is_alive():
            self.receive_thread.join(timeout=1.0)  # Wait a bit
            if self.receive_thread.is_alive():
                self.log_message("Receive thread did not terminate cleanly.")

        self.master.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    gui = ChessGUI(root)
    root.mainloop()
