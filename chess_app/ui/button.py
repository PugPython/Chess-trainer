"""Styled UI button with hover animation."""

from __future__ import annotations

from typing import Optional

import pygame

from chess_app.config import Config, Color


class Button:
    """Animated button with shadow, highlight, and smooth hover transition."""

    __slots__ = (
        "rect", "text", "_colors", "_font",
        "_hovered", "_hover_t", "_label",
    )

    HOVER_SPEED: float = 0.15
    BORDER_RADIUS: int = 10

    def __init__(
        self,
        text: str,
        x: int, y: int, w: int, h: int,
        colors: tuple[Color, Color] = (
            Config.THEME.btn_primary, Config.THEME.btn_primary_hover,
        ),
        font: Optional[pygame.font.Font] = None,
    ) -> None:
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self._colors = colors
        self._font = font or pygame.font.SysFont("Arial", 18, bold=True)
        self._hovered = False
        self._hover_t: float = 0.0
        self._label: pygame.Surface = self._font.render(text, True, Config.THEME.white)

    # ------------------------------------------------------------------
    #  Drawing
    # ------------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        # Smooth hover interpolation
        if self._hovered and self._hover_t < 1.0:
            self._hover_t = min(1.0, self._hover_t + self.HOVER_SPEED)
        elif not self._hovered and self._hover_t > 0.0:
            self._hover_t = max(0.0, self._hover_t - self.HOVER_SPEED)

        color = self._interpolated_color()
        br = self.BORDER_RADIUS
        theme = Config.THEME

        # Double shadow for depth
        pygame.draw.rect(surface, theme.shadow_dark, self.rect.move(4, 4), border_radius=br)
        pygame.draw.rect(surface, theme.panel_bg, self.rect.move(2, 2), border_radius=br)

        # Body
        pygame.draw.rect(surface, color, self.rect, border_radius=br)

        # Top highlight (3D effect)
        hl = pygame.Rect(self.rect.x + 2, self.rect.y + 2,
                         self.rect.width - 4, self.rect.height // 3)
        pygame.draw.rect(surface, _brighten(color, 30), hl, border_radius=br - 2)

        # Border
        pygame.draw.rect(surface, _brighten(color, 60), self.rect, 2, border_radius=br)

        # Label
        surface.blit(self._label, self._label.get_rect(center=self.rect.center))

    # ------------------------------------------------------------------
    #  Hit testing
    # ------------------------------------------------------------------
    def contains(self, pos: tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)

    def update_hover(self, pos: tuple[int, int]) -> None:
        self._hovered = self.contains(pos)

    # ------------------------------------------------------------------
    #  Internal
    # ------------------------------------------------------------------
    def _interpolated_color(self) -> Color:
        base, hover = self._colors
        t = self._hover_t
        return (
            int(base[0] + (hover[0] - base[0]) * t),
            int(base[1] + (hover[1] - base[1]) * t),
            int(base[2] + (hover[2] - base[2]) * t),
        )


def _brighten(color: Color, amount: int) -> Color:
    return (
        min(255, color[0] + amount),
        min(255, color[1] + amount),
        min(255, color[2] + amount),
    )
