"""
Advanced chess AI engine.

Features:
  - Piece-Square Tables (positional play)
  - Negamax with alpha-beta pruning
  - Quiescence search (captures at leaf nodes)
  - Move ordering: MVV-LVA, killer moves, history heuristic
  - Transposition table
  - Null-move pruning (R=2)
  - Iterative deepening
  - Difficulty levels
"""

from __future__ import annotations

from enum import IntEnum
from typing import Optional

import chess
import chess.polyglot

from chess_app.config import Config


# ======================================================================
#  Difficulty
# ======================================================================
class Difficulty(IntEnum):
    EASY = 1
    MEDIUM = 2
    HARD = 3

    @property
    def depth(self) -> int:
        return {Difficulty.EASY: 2, Difficulty.MEDIUM: 4, Difficulty.HARD: 6}[self]

    @property
    def label(self) -> str:
        return {Difficulty.EASY: "Лёгкий", Difficulty.MEDIUM: "Средний", Difficulty.HARD: "Сложный"}[self]

    def next(self) -> "Difficulty":
        members = list(Difficulty)
        idx = members.index(self)
        return members[(idx + 1) % len(members)]


# ======================================================================
#  Piece-Square Tables  (from White's perspective; flipped for Black)
#  Values in centipawns — added to base piece value per square.
# ======================================================================

# fmt: off
_PAWN_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0,
]

_KNIGHT_PST = [
   -50,-40,-30,-30,-30,-30,-40,-50,
   -40,-20,  0,  0,  0,  0,-20,-40,
   -30,  0, 10, 15, 15, 10,  0,-30,
   -30,  5, 15, 20, 20, 15,  5,-30,
   -30,  0, 15, 20, 20, 15,  0,-30,
   -30,  5, 10, 15, 15, 10,  5,-30,
   -40,-20,  0,  5,  5,  0,-20,-40,
   -50,-40,-30,-30,-30,-30,-40,-50,
]

_BISHOP_PST = [
   -20,-10,-10,-10,-10,-10,-10,-20,
   -10,  0,  0,  0,  0,  0,  0,-10,
   -10,  0, 10, 10, 10, 10,  0,-10,
   -10,  5,  5, 10, 10,  5,  5,-10,
   -10,  0,  5, 10, 10,  5,  0,-10,
   -10, 10, 10, 10, 10, 10, 10,-10,
   -10,  5,  0,  0,  0,  0,  5,-10,
   -20,-10,-10,-10,-10,-10,-10,-20,
]

_ROOK_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  0,  5,  5,  0,  0,  0,
]

_QUEEN_PST = [
   -20,-10,-10, -5, -5,-10,-10,-20,
   -10,  0,  0,  0,  0,  0,  0,-10,
   -10,  0,  5,  5,  5,  5,  0,-10,
    -5,  0,  5,  5,  5,  5,  0, -5,
     0,  0,  5,  5,  5,  5,  0, -5,
   -10,  5,  5,  5,  5,  5,  0,-10,
   -10,  0,  5,  0,  0,  0,  0,-10,
   -20,-10,-10, -5, -5,-10,-10,-20,
]

_KING_MG_PST = [
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -20,-30,-30,-40,-40,-30,-30,-20,
   -10,-20,-20,-20,-20,-20,-20,-10,
    20, 20,  0,  0,  0,  0, 20, 20,
    20, 30, 10,  0,  0, 10, 30, 20,
]

_KING_EG_PST = [
   -50,-40,-30,-20,-20,-30,-40,-50,
   -30,-20,-10,  0,  0,-10,-20,-30,
   -30,-10, 20, 30, 30, 20,-10,-30,
   -30,-10, 30, 40, 40, 30,-10,-30,
   -30,-10, 30, 40, 40, 30,-10,-30,
   -30,-10, 20, 30, 30, 20,-10,-30,
   -30,-30,  0,  0,  0,  0,-30,-30,
   -50,-30,-30,-30,-30,-30,-30,-50,
]
# fmt: on

# Lookup: piece_type -> PST (from white's perspective, A1=index 0)
_PST_MG: dict[int, list[int]] = {
    chess.PAWN:   _PAWN_PST,
    chess.KNIGHT: _KNIGHT_PST,
    chess.BISHOP: _BISHOP_PST,
    chess.ROOK:   _ROOK_PST,
    chess.QUEEN:  _QUEEN_PST,
    chess.KING:   _KING_MG_PST,
}

_PIECE_BASE: dict[int, int] = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}

# For MVV-LVA move ordering
_CAPTURE_VALUES = {
    chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3,
    chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100,
}

# Infinity sentinel
_INF = 999_999
_MATE = 50_000


def _flip_sq(sq: int) -> int:
    """Flip square vertically (mirror rank for black)."""
    return sq ^ 56  # XOR with 56 flips rank


def _is_endgame(board: chess.Board) -> bool:
    """Heuristic: endgame if no queens or very few pieces."""
    queens = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))
    if queens == 0:
        return True
    minors = (
        len(board.pieces(chess.KNIGHT, chess.WHITE)) + len(board.pieces(chess.BISHOP, chess.WHITE))
        + len(board.pieces(chess.KNIGHT, chess.BLACK)) + len(board.pieces(chess.BISHOP, chess.BLACK))
    )
    rooks = len(board.pieces(chess.ROOK, chess.WHITE)) + len(board.pieces(chess.ROOK, chess.BLACK))
    return (queens <= 1 and rooks == 0 and minors <= 1)


# ======================================================================
#  Transposition table entry
# ======================================================================
_TT_EXACT = 0
_TT_ALPHA = 1  # upper bound
_TT_BETA  = 2  # lower bound


class _TTEntry:
    __slots__ = ("key", "depth", "score", "flag", "best_move")

    def __init__(self, key: int, depth: int, score: int, flag: int,
                 best_move: Optional[chess.Move]) -> None:
        self.key = key
        self.depth = depth
        self.score = score
        self.flag = flag
        self.best_move = best_move


# ======================================================================
#  AI Engine
# ======================================================================
class AIEngine:
    """Advanced chess engine with iterative deepening and modern search."""

    def __init__(self, difficulty: Difficulty = Difficulty.MEDIUM) -> None:
        self.difficulty = difficulty
        self._tt: dict[int, _TTEntry] = {}
        self._tt_max = 100_000
        self._killers: list[list[Optional[chess.Move]]] = [
            [None, None] for _ in range(64)
        ]
        self._history: dict[tuple[bool, int, int], int] = {}
        self._nodes: int = 0

    @property
    def depth(self) -> int:
        return self.difficulty.depth

    def set_difficulty(self, diff: Difficulty) -> None:
        self.difficulty = diff
        self._tt.clear()

    def cycle_difficulty(self) -> Difficulty:
        self.difficulty = self.difficulty.next()
        self._tt.clear()
        return self.difficulty

    # ------------------------------------------------------------------
    #  Static evaluation
    # ------------------------------------------------------------------
    def evaluate(self, board: chess.Board) -> int:
        """Evaluate from the perspective of the side to move."""
        if board.is_checkmate():
            return -_MATE
        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        endgame = _is_endgame(board)
        score = 0

        for piece_type in chess.PIECE_TYPES:
            pst = _PST_MG[piece_type]
            base = _PIECE_BASE[piece_type]

            for sq in board.pieces(piece_type, chess.WHITE):
                idx = _flip_sq(sq)  # PST is from White's top-down view
                pos_bonus = pst[idx]
                if piece_type == chess.KING and endgame:
                    pos_bonus = _KING_EG_PST[idx]
                score += base + pos_bonus

            for sq in board.pieces(piece_type, chess.BLACK):
                idx = sq  # Black squares are already in the right orientation
                pos_bonus = pst[idx]
                if piece_type == chess.KING and endgame:
                    pos_bonus = _KING_EG_PST[idx]
                score -= base + pos_bonus

        # Bishop pair bonus
        if len(board.pieces(chess.BISHOP, chess.WHITE)) >= 2:
            score += 30
        if len(board.pieces(chess.BISHOP, chess.BLACK)) >= 2:
            score -= 30

        # Mobility bonus (scaled down)
        score += board.legal_moves.count() * 2

        # Flip for side to move
        if not board.turn:  # BLACK
            score = -score

        return score

    # ------------------------------------------------------------------
    #  Move ordering
    # ------------------------------------------------------------------
    def _order_moves(
        self, board: chess.Board, moves: list[chess.Move],
        tt_move: Optional[chess.Move], ply: int,
    ) -> list[chess.Move]:
        scored: list[tuple[int, chess.Move]] = []

        for move in moves:
            s = 0
            if move == tt_move:
                s = 1_000_000  # TT move first
            elif board.is_capture(move):
                # MVV-LVA: Most Valuable Victim - Least Valuable Attacker
                victim = board.piece_type_at(move.to_square)
                attacker = board.piece_type_at(move.from_square)
                if victim and attacker:
                    s = 100_000 + _CAPTURE_VALUES.get(victim, 0) * 10 - _CAPTURE_VALUES.get(attacker, 0)
                else:
                    s = 100_000
            elif move.promotion:
                s = 90_000 + _PIECE_BASE.get(move.promotion, 0)
            elif ply < 64:
                # Killer heuristic
                if move == self._killers[ply][0]:
                    s = 80_000
                elif move == self._killers[ply][1]:
                    s = 70_000
                else:
                    # History heuristic
                    key = (board.turn, move.from_square, move.to_square)
                    s = self._history.get(key, 0)

            if board.gives_check(move):
                s += 50_000

            scored.append((s, move))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in scored]

    def _store_killer(self, move: chess.Move, ply: int) -> None:
        if ply >= 64:
            return
        if move != self._killers[ply][0]:
            self._killers[ply][1] = self._killers[ply][0]
            self._killers[ply][0] = move

    def _store_history(self, board: chess.Board, move: chess.Move, depth: int) -> None:
        key = (board.turn, move.from_square, move.to_square)
        self._history[key] = self._history.get(key, 0) + depth * depth

    # ------------------------------------------------------------------
    #  Quiescence search — resolve captures to avoid horizon effect
    # ------------------------------------------------------------------
    def _quiesce(self, board: chess.Board, alpha: int, beta: int) -> int:
        self._nodes += 1

        stand_pat = self.evaluate(board)
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat

        # Only search captures and promotions
        capture_moves = [m for m in board.legal_moves if board.is_capture(m) or m.promotion]

        # Order captures by MVV-LVA
        def capture_score(m: chess.Move) -> int:
            v = board.piece_type_at(m.to_square)
            a = board.piece_type_at(m.from_square)
            s = _CAPTURE_VALUES.get(v, 0) * 10 - _CAPTURE_VALUES.get(a, 0) if v and a else 0
            if m.promotion:
                s += 90
            return s

        capture_moves.sort(key=capture_score, reverse=True)

        for move in capture_moves:
            board.push(move)
            score = -self._quiesce(board, -beta, -alpha)
            board.pop()

            if score >= beta:
                return beta
            if score > alpha:
                alpha = score

        return alpha

    # ------------------------------------------------------------------
    #  Negamax with alpha-beta + enhancements
    # ------------------------------------------------------------------
    def _negamax(
        self, board: chess.Board, depth: int, alpha: int, beta: int, ply: int,
    ) -> int:
        self._nodes += 1
        alpha_orig = alpha

        # Transposition table probe
        pos_key = chess.polyglot.zobrist_hash(board)
        tt_entry = self._tt.get(pos_key)
        tt_move: Optional[chess.Move] = None

        if tt_entry and tt_entry.key == pos_key and tt_entry.depth >= depth:
            if tt_entry.flag == _TT_EXACT:
                return tt_entry.score
            elif tt_entry.flag == _TT_BETA:
                alpha = max(alpha, tt_entry.score)
            elif tt_entry.flag == _TT_ALPHA:
                beta = min(beta, tt_entry.score)
            if alpha >= beta:
                return tt_entry.score
            tt_move = tt_entry.best_move
        elif tt_entry:
            tt_move = tt_entry.best_move

        # Terminal nodes
        if board.is_game_over():
            if board.is_checkmate():
                return -_MATE + ply  # Prefer shorter mates
            return 0  # Draw

        if depth <= 0:
            return self._quiesce(board, alpha, beta)

        # Null-move pruning (not in check, not in endgame with few pieces)
        if (depth >= 3 and not board.is_check() and ply > 0
                and not _is_endgame(board)):
            board.push(chess.Move.null())
            score = -self._negamax(board, depth - 3, -beta, -beta + 1, ply + 1)
            board.pop()
            if score >= beta:
                return beta

        moves = list(board.legal_moves)
        moves = self._order_moves(board, moves, tt_move, ply)

        best_score = -_INF
        best_move: Optional[chess.Move] = None

        for i, move in enumerate(moves):
            board.push(move)

            # Late-move reduction: reduce depth for late quiet moves
            if (i >= 4 and depth >= 3 and not board.is_check()
                    and not board.is_capture(move) and not move.promotion):
                score = -self._negamax(board, depth - 2, -alpha - 1, -alpha, ply + 1)
                if score > alpha:
                    score = -self._negamax(board, depth - 1, -beta, -alpha, ply + 1)
            else:
                score = -self._negamax(board, depth - 1, -beta, -alpha, ply + 1)

            board.pop()

            if score > best_score:
                best_score = score
                best_move = move

            if score > alpha:
                alpha = score
                # History bonus for good quiet moves
                if not board.is_capture(move):
                    self._store_history(board, move, depth)

            if alpha >= beta:
                # Killer move for quiet moves that cause beta cutoff
                if not board.is_capture(move):
                    self._store_killer(move, ply)
                break

        # Store in transposition table
        if best_score <= alpha_orig:
            flag = _TT_ALPHA
        elif best_score >= beta:
            flag = _TT_BETA
        else:
            flag = _TT_EXACT

        if len(self._tt) >= self._tt_max:
            self._tt.clear()

        self._tt[pos_key] = _TTEntry(pos_key, depth, best_score, flag, best_move)

        return best_score

    # ------------------------------------------------------------------
    #  Public API: iterative deepening
    # ------------------------------------------------------------------
    def best_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Find best move using iterative deepening to target depth."""
        self._nodes = 0
        self._history.clear()
        max_depth = self.depth

        best: Optional[chess.Move] = None

        for d in range(1, max_depth + 1):
            alpha = -_INF
            beta = _INF
            best_score = -_INF

            moves = list(board.legal_moves)
            # Use TT for move ordering at root
            pos_key = chess.polyglot.zobrist_hash(board)
            tt_entry = self._tt.get(pos_key)
            tt_move = tt_entry.best_move if tt_entry else None
            moves = self._order_moves(board, moves, tt_move, 0)

            for move in moves:
                board.push(move)
                score = -self._negamax(board, d - 1, -beta, -alpha, 1)
                board.pop()

                if score > best_score:
                    best_score = score
                    best = move

                alpha = max(alpha, score)

        return best
