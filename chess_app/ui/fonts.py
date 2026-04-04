"""Cross-platform font loading."""

from __future__ import annotations

import platform
import pygame


# Font candidates per platform for chess piece rendering
_PIECE_FONT_CANDIDATES: dict[str, list[str]] = {
    "Windows": ["Segoe UI Symbol", "Arial Unicode MS", "DejaVu Sans"],
    "Linux": ["DejaVu Sans", "Noto Sans Symbols2", "FreeSerif", "Liberation Sans"],
    "Darwin": ["Apple Symbols", "Arial Unicode MS", "Menlo"],
}


class FontManager:
    """Loads and caches all application fonts."""

    __slots__ = ("_fonts",)

    def __init__(self, square_size: int) -> None:
        self._fonts: dict[str, pygame.font.Font] = {
            "piece": self._load_piece_font(square_size),
            "lg":    pygame.font.SysFont("Arial", 30, bold=True),
            "md":    pygame.font.SysFont("Arial", 23),
            "sm":    pygame.font.SysFont("Arial", 18),
            "xs":    pygame.font.SysFont("Arial", 16),
            "timer": pygame.font.SysFont("Arial", 34, bold=True),
        }

    def __getitem__(self, key: str) -> pygame.font.Font:
        return self._fonts[key]

    @staticmethod
    def _load_piece_font(size: int) -> pygame.font.Font:
        system = platform.system()
        candidates = _PIECE_FONT_CANDIDATES.get(system, _PIECE_FONT_CANDIDATES["Linux"])
        for name in candidates:
            try:
                font = pygame.font.SysFont(name, size // 2)
                if font.get_height() > 0:
                    return font
            except Exception:
                continue
        return pygame.font.Font(None, size // 2)
