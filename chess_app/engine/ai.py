"""Minimax AI engine with alpha-beta pruning."""

from __future__ import annotations

from typing import Optional

import chess

from chess_app.config import Config


class AIEngine:
    """Chess AI that plays as the minimizing side (black)."""

    __slots__ = ("depth", "_cache", "_max_cache")

    def __init__(self, depth: int = Config.AI_DEPTH, max_cache: int = 2048) -> None:
        self.depth = depth
        self._cache: dict[str, int] = {}
        self._max_cache = max_cache

    # ------------------------------------------------------------------
    #  Position evaluation
    # ------------------------------------------------------------------
    def evaluate(self, board: chess.Board) -> int:
        """Evaluate position in centipawns (positive = white advantage)."""
        if board.is_checkmate():
            return -20_000 if board.turn == chess.WHITE else 20_000
        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        fen = board.fen()
        cached = self._cache.get(fen)
        if cached is not None:
            return cached

        score = self._material_score(board)
        score += self._mobility_bonus(board)

        if len(self._cache) >= self._max_cache:
            self._cache.clear()
        self._cache[fen] = score
        return score

    @staticmethod
    def _material_score(board: chess.Board) -> int:
        """Sum of material difference (white - black)."""
        score = 0
        for piece_type, value in Config.PIECE_VALUES.items():
            if piece_type == chess.KING:
                continue
            whites = len(board.pieces(piece_type, chess.WHITE))
            blacks = len(board.pieces(piece_type, chess.BLACK))
            score += value * (whites - blacks)
        return score

    @staticmethod
    def _mobility_bonus(board: chess.Board) -> int:
        """Small bonus for the side with more legal moves."""
        moves = board.legal_moves.count()
        return moves if board.turn == chess.WHITE else -moves

    # ------------------------------------------------------------------
    #  Minimax with alpha-beta
    # ------------------------------------------------------------------
    def _minimax(
        self,
        board: chess.Board,
        depth: int,
        alpha: float,
        beta: float,
        maximizing: bool,
    ) -> float:
        if depth == 0 or board.is_game_over():
            return self.evaluate(board)

        if maximizing:
            best = -float("inf")
            for move in board.legal_moves:
                board.push(move)
                best = max(best, self._minimax(board, depth - 1, alpha, beta, False))
                board.pop()
                alpha = max(alpha, best)
                if beta <= alpha:
                    break
            return best

        best = float("inf")
        for move in board.legal_moves:
            board.push(move)
            best = min(best, self._minimax(board, depth - 1, alpha, beta, True))
            board.pop()
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best

    # ------------------------------------------------------------------
    #  Public API
    # ------------------------------------------------------------------
    def best_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Return the best move for the current side (minimizing for black)."""
        best_move: Optional[chess.Move] = None
        best_val = float("inf")

        for move in board.legal_moves:
            board.push(move)
            val = self._minimax(
                board, self.depth - 1, -float("inf"), float("inf"), True
            )
            board.pop()
            if val < best_val:
                best_val = val
                best_move = move

        return best_move
