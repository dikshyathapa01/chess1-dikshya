import chess


class ChessGame:
    def __init__(self) -> None:
        self.board = chess.Board()
        self.last_move = None

    def to_state(self) -> dict:
        return {
            "fen": self.board.fen(),
            "turn": "w" if self.board.turn else "b",
            "inCheck": self.board.is_check(),
            "isGameOver": self.board.is_game_over(),
            "result": self.board.result() if self.board.is_game_over() else None,
            "lastMove": self.last_move,
        }

    def make_move(self, from_square: str, to_square: str, promotion: str = "q") -> bool:
        try:
            move_uci = f"{from_square}{to_square}"
            if promotion and (to_square.endswith("8") or to_square.endswith("1")):
                move_uci = f"{move_uci}{promotion.lower()}"

            move = chess.Move.from_uci(move_uci)
            if move in self.board.legal_moves:
                piece = self.board.piece_at(move.from_square)
                captured = self.board.piece_at(move.to_square)
                san = self.board.san(move)
                self.board.push(move)
                self.last_move = {
                    "from": from_square,
                    "to": to_square,
                    "piece": piece.symbol().lower() if piece else None,
                    "color": "w" if piece and piece.color else "b",
                    "captured": captured.symbol().lower() if captured else None,
                    "promotion": promotion.lower() if len(move_uci) == 5 else None,
                    "san": san,
                }
                return True
            return False
        except ValueError:
            return False

    def reset(self) -> None:
        self.board.reset()
        self.last_move = None
