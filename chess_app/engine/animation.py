"""Piece movement animation state."""

from __future__ import annotations

import time
from typing import Optional

import chess

from chess_app.config import Config


class AnimationState:
    """Tracks a single piece animation from one square to another."""

    __slots__ = ("active", "piece", "from_sq", "to_sq", "_start_time")

    def __init__(self) -> None:
        self.active: bool = False
        self.piece: Optional[chess.Piece] = None
        self.from_sq: Optional[chess.Square] = None
        self.to_sq: Optional[chess.Square] = None
        self._start_time: float = 0.0

    def start(self, piece: chess.Piece, from_sq: chess.Square, to_sq: chess.Square) -> None:
        self.active = True
        self.piece = piece
        self.from_sq = from_sq
        self.to_sq = to_sq
        self._start_time = time.time()

    def stop(self) -> None:
        self.active = False

    @property
    def progress(self) -> float:
        """Animation progress from 0.0 to 1.0."""
        if not self.active:
            return 1.0
        elapsed = time.time() - self._start_time
        return min(1.0, elapsed / Config.ANIM_DURATION)

    def update(self) -> None:
        """Auto-stop animation when it reaches 100%."""
        if self.active and self.progress >= 1.0:
            self.stop()
