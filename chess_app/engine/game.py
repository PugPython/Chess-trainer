"""Core game logic — no rendering, pure state management."""

from __future__ import annotations

import random
from enum import Enum, auto
from typing import Optional

import chess
import pygame

from chess_app.config import Config, Puzzle
from chess_app.engine.ai import AIEngine
from chess_app.engine.animation import AnimationState
from chess_app.engine.timer import PlayerTimer


class GameMode(Enum):
    TRAINING = auto()
    PUZZLE = auto()
    COMPUTER = auto()


class MoveResult:
    """Result of attempting a move."""

    __slots__ = ("success", "san")

    def __init__(self, success: bool, san: str = "") -> None:
        self.success = success
        self.san = san


class ChessGame:
    """
    Pure game logic — no rendering.
    Renderers read this object's state to draw the UI.
    """

    def __init__(self, ai: AIEngine) -> None:
        self.ai = ai
        self.mode: GameMode = GameMode.TRAINING
        self.board: chess.Board = chess.Board()

        # Selection state
        self.selected: Optional[chess.Square] = None
        self.legal_moves: list[chess.Move] = []

        # History
        self.move_history: list[str] = []
        self.last_move: Optional[chess.Move] = None

        # Message
        self.message: str = ""
        self.message_time: int = 0
        self.message_color: tuple[int, int, int] = Config.THEME.info

        # Puzzle
        self._puzzle: Optional[Puzzle] = None
        self.score: int = 0
        self.total: int = 0

        # Computer color
        self.computer_color: chess.Color = chess.BLACK

        # Sub-objects
        self.white_timer = PlayerTimer()
        self.black_timer = PlayerTimer()
        self.anim = AnimationState()

    # ------------------------------------------------------------------
    #  Reset
    # ------------------------------------------------------------------
    def _reset(self, board: chess.Board | None = None) -> None:
        self.board = board or chess.Board()
        self.selected = None
        self.legal_moves = []
        self.last_move = None
        self.move_history = []
        self.anim.stop()
        self.white_timer.reset()
        self.black_timer.reset()

    # ------------------------------------------------------------------
    #  Game modes
    # ------------------------------------------------------------------
    def start_training(self) -> None:
        self._reset()
        self.mode = GameMode.TRAINING
        self.score = self.total = 0
        self.set_message("Тренировка. Ход белых.")

    def start_puzzle(self) -> None:
        puzzles = Config.puzzles()
        self._puzzle = random.choice(puzzles)
        self._reset(chess.Board(self._puzzle.fen))
        self.mode = GameMode.PUZZLE
        title = f" — {self._puzzle.title}" if self._puzzle.title else ""
        self.set_message(f"Найдите лучший ход!{title}")

    def start_vs_computer(self) -> None:
        self._reset()
        self.mode = GameMode.COMPUTER
        self.score = self.total = 0
        self.set_message("Вы — белые. Ваш ход!")

    # ------------------------------------------------------------------
    #  Messages
    # ------------------------------------------------------------------
    def set_message(
        self, text: str, *, error: bool = False, success: bool = False
    ) -> None:
        self.message = text
        self.message_time = pygame.time.get_ticks()
        theme = Config.THEME
        if error:
            self.message_color = theme.error
        elif success:
            self.message_color = theme.success
        else:
            self.message_color = theme.info

    @property
    def message_expired(self) -> bool:
        if not self.message:
            return True
        return (pygame.time.get_ticks() - self.message_time) > Config.MESSAGE_TTL_MS

    # ------------------------------------------------------------------
    #  Coordinate helpers
    # ------------------------------------------------------------------
    @staticmethod
    def pos_to_square(pos: tuple[int, int]) -> Optional[chess.Square]:
        """Convert pixel position to chess square (or None if outside board)."""
        x, y = pos
        if not (0 <= x < Config.BOARD_SIZE and 0 <= y < Config.BOARD_SIZE):
            return None
        return chess.square(x // Config.SQUARE_SIZE, 7 - y // Config.SQUARE_SIZE)

    # ------------------------------------------------------------------
    #  Making moves
    # ------------------------------------------------------------------
    def make_move(self, from_sq: chess.Square, to_sq: chess.Square) -> MoveResult:
        piece = self.board.piece_at(from_sq)
        if piece is None:
            return MoveResult(False)

        # Auto-promote pawns to queen
        promotion = None
        if piece.piece_type == chess.PAWN:
            rank = chess.square_rank(to_sq)
            if (piece.color == chess.WHITE and rank == 7) or (
                piece.color == chess.BLACK and rank == 0
            ):
                promotion = chess.QUEEN

        move = chess.Move(from_sq, to_sq, promotion=promotion)
        if move not in self.board.legal_moves:
            return MoveResult(False)

        san = self.board.san(move)
        self.anim.start(piece, move.from_square, move.to_square)
        self.board.push(move)
        self.last_move = move
        self.move_history.append(san)
        return MoveResult(True, san)

    def undo_move(self) -> None:
        if not self.board.move_stack:
            self.set_message("Нечего отменять.", error=True)
            return

        # In computer mode undo both player and computer moves
        pops = 2 if (self.mode == GameMode.COMPUTER and len(self.board.move_stack) >= 2) else 1
        for _ in range(pops):
            self.board.pop()
            if self.move_history:
                self.move_history.pop()

        self.last_move = self.board.peek() if self.board.move_stack else None
        self.selected = None
        self.legal_moves = []
        self.anim.stop()
        self.set_message("Ход отменён.")

    # ------------------------------------------------------------------
    #  Player click handling
    # ------------------------------------------------------------------
    def process_click(self, pos: tuple[int, int]) -> None:
        if self.board.is_game_over():
            return
        if self.mode == GameMode.COMPUTER and self.board.turn == self.computer_color:
            return

        sq = self.pos_to_square(pos)
        if sq is None:
            self.selected = None
            self.legal_moves = []
            return

        piece = self.board.piece_at(sq)

        # First click — select own piece
        if self.selected is None:
            if piece and piece.color == self.board.turn:
                self._select(sq)
            return

        # Clicking another own piece — reselect
        if piece and piece.color == self.board.turn:
            self._select(sq)
            return

        # Attempting move
        result = self.make_move(self.selected, sq)
        self.selected = None
        self.legal_moves = []

        if result.success:
            self._after_move(result.san)
        else:
            self.set_message("Недопустимый ход!", error=True)

    def _select(self, sq: chess.Square) -> None:
        self.selected = sq
        self.legal_moves = [m for m in self.board.legal_moves if m.from_square == sq]

    # ------------------------------------------------------------------
    #  Post-move logic
    # ------------------------------------------------------------------
    def _after_move(self, san: str) -> None:
        if self.board.is_game_over():
            self.set_message(f"Игра окончена! {self.board.result()}", success=True)
            return

        if self.mode == GameMode.PUZZLE:
            self._check_puzzle(san)
        elif self.mode == GameMode.TRAINING:
            who = "Ход чёрных." if self.board.turn == chess.BLACK else "Ход белых."
            self.set_message(who)
        elif self.mode == GameMode.COMPUTER:
            self.set_message("Компьютер думает...")

    def _check_puzzle(self, san: str) -> None:
        self.total += 1
        if self._puzzle and self._puzzle.solution:
            clean = lambda s: s.replace("+", "").replace("#", "").strip()
            if clean(san) == clean(self._puzzle.solution):
                self.score += 1
                self.set_message("Правильно! Следующая задача...", success=True)
            else:
                self.set_message(
                    f"Неверно. Ответ: {self._puzzle.solution}", error=True
                )
        else:
            self.set_message("Ход записан. Продолжайте.", success=True)
        self.start_puzzle()

    # ------------------------------------------------------------------
    #  AI move
    # ------------------------------------------------------------------
    def computer_move(self) -> None:
        if self.board.is_game_over():
            return
        move = self.ai.best_move(self.board)
        if move is None:
            return

        san = self.board.san(move)
        piece = self.board.piece_at(move.from_square)
        if piece:
            self.anim.start(piece, move.from_square, move.to_square)
        self.board.push(move)
        self.last_move = move
        self.move_history.append(san)
        self.set_message(f"Компьютер: {san}")

    # ------------------------------------------------------------------
    #  Timer update
    # ------------------------------------------------------------------
    def update_timers(self, dt: float) -> None:
        if self.mode == GameMode.PUZZLE or self.board.is_game_over() or self.anim.active:
            return
        if self.board.turn == chess.WHITE:
            self.white_timer.tick(dt)
        else:
            self.black_timer.tick(dt)

    # ------------------------------------------------------------------
    #  Query helpers for renderers
    # ------------------------------------------------------------------
    @property
    def is_computer_turn(self) -> bool:
        return (
            self.mode == GameMode.COMPUTER
            and self.board.turn == self.computer_color
            and not self.board.is_game_over()
            and not self.anim.active
        )
