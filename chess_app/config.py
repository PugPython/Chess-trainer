"""Centralized configuration — all constants in one place."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import chess


# ---------------------------------------------------------------------------
#  Color type alias
# ---------------------------------------------------------------------------
Color = tuple[int, int, int]
ColorAlpha = tuple[int, int, int, int]


# ---------------------------------------------------------------------------
#  Puzzle definition
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class Puzzle:
    fen: str
    solution: Optional[str] = None
    title: str = ""


# ---------------------------------------------------------------------------
#  Main configuration
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class Theme:
    """Visual theme — immutable value object."""

    # Board
    light_square: Color = (210, 195, 170)
    dark_square: Color = (100, 85, 60)
    board_border: Color = (45, 35, 25)

    # Background
    bg_dark: Color = (15, 15, 25)
    bg_darker: Color = (8, 8, 14)
    panel_bg: Color = (25, 25, 40)
    card_bg: Color = (40, 40, 62)
    card_hover: Color = (50, 50, 75)
    shadow_dark: Color = (5, 5, 10)

    # Overlays
    select_overlay: ColorAlpha = (255, 240, 100, 180)
    highlight_overlay: ColorAlpha = (120, 220, 80, 160)
    capture_overlay: ColorAlpha = (220, 120, 80, 160)
    last_move_overlay: ColorAlpha = (200, 210, 60, 140)

    # UI
    white: Color = (255, 255, 255)
    black: Color = (0, 0, 0)
    error: Color = (235, 100, 100)
    success: Color = (100, 220, 100)
    info: Color = (170, 200, 255)
    btn_primary: Color = (80, 140, 200)
    btn_primary_hover: Color = (120, 180, 255)
    btn_danger: Color = (200, 80, 80)
    btn_danger_hover: Color = (240, 120, 120)


class Config:
    """Application-wide configuration singleton."""

    # --- Layout -----------------------------------------------------------
    SCREEN_WIDTH: int = 1440
    SCREEN_HEIGHT: int = 960
    BOARD_SIZE: int = 960
    SQUARE_SIZE: int = BOARD_SIZE // 8          # 120 px
    INFO_PANEL_X: int = BOARD_SIZE
    INFO_PANEL_W: int = SCREEN_WIDTH - BOARD_SIZE  # 480 px
    FPS: int = 60

    # --- Gameplay ---------------------------------------------------------
    ANIM_DURATION: float = 0.20
    DEFAULT_TIME_SEC: int = 5 * 60
    AI_DEPTH: int = 2
    AI_DELAY_MS: int = 250
    MESSAGE_TTL_MS: int = 5000

    # --- Piece values (centipawns) ----------------------------------------
    PIECE_VALUES: dict[int, int] = {
        chess.PAWN: 100,
        chess.KNIGHT: 320,
        chess.BISHOP: 330,
        chess.ROOK: 500,
        chess.QUEEN: 900,
        chess.KING: 20_000,
    }

    # --- Piece unicode symbols --------------------------------------------
    PIECE_SYMBOLS: dict[str, str] = {
        "P": "\u2659", "N": "\u2658", "B": "\u2657", "R": "\u2656",
        "Q": "\u2655", "K": "\u2654",
        "p": "\u265F", "n": "\u265E", "b": "\u265D", "r": "\u265C",
        "q": "\u265B", "k": "\u265A",
    }

    # --- Theme ------------------------------------------------------------
    THEME: Theme = Theme()

    # --- Puzzles ----------------------------------------------------------
    _puzzles: list[Puzzle] | None = None

    @classmethod
    def puzzles(cls) -> list[Puzzle]:
        """Load puzzles lazily — first from JSON file, then fallback to built-in."""
        if cls._puzzles is not None:
            return cls._puzzles

        json_path = Path(__file__).parent / "data" / "puzzles.json"
        if json_path.exists():
            with open(json_path, encoding="utf-8") as f:
                raw = json.load(f)
            cls._puzzles = [Puzzle(**entry) for entry in raw]
        else:
            cls._puzzles = cls._builtin_puzzles()
        return cls._puzzles

    @staticmethod
    def _builtin_puzzles() -> list[Puzzle]:
        return [
            Puzzle("8/8/8/8/3k4/8/3R4/8 w - - 0 1", "Rd4", "Мат в 1 ход"),
            Puzzle("8/8/8/8/8/2K5/8/k7 w - - 0 1", "Kb3", "Оппозиция"),
            Puzzle(
                "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
                None,
                "Итальянская партия",
            ),
            Puzzle(
                "r2qkbnr/ppp2ppp/2np4/4p3/2BPP3/5N2/PPP2PPP/RNBQK2R b KQkq d3 0 5",
                None,
                "Защита двух коней",
            ),
            Puzzle("8/8/8/8/8/8/6K1/4k2R w - - 0 1", "Rh1", "Мат ладьёй"),
            Puzzle(
                "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",
                None,
                "Русская партия",
            ),
        ]
