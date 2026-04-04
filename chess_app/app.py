"""Main application — event loop, screen management, button wiring."""

from __future__ import annotations

import sys

import pygame

from chess_app.config import Config
from chess_app.engine.ai import AIEngine, Difficulty
from chess_app.engine.game import ChessGame, GameMode
from chess_app.ui.board_renderer import BoardRenderer
from chess_app.ui.button import Button
from chess_app.ui.fonts import FontManager
from chess_app.ui.panel_renderer import PanelRenderer


class Application:
    """Top-level controller — owns the pygame window and main loop."""

    def __init__(self) -> None:
        pygame.init()
        self._screen = pygame.display.set_mode(
            (Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT),
        )
        pygame.display.set_caption("Шахматы v3.0")
        self._clock = pygame.time.Clock()

        self._fonts = FontManager(Config.SQUARE_SIZE)
        self._game = ChessGame(ai=AIEngine(Difficulty.MEDIUM))
        self._game.start_training()

        self._board_renderer = BoardRenderer(self._screen, self._fonts)
        self._panel_renderer = PanelRenderer(self._screen, self._fonts)
        self._buttons = self._create_buttons()

    # ------------------------------------------------------------------
    #  Buttons
    # ------------------------------------------------------------------
    def _create_buttons(self) -> list[Button]:
        bx = Config.INFO_PANEL_X + 20
        bw = Config.INFO_PANEL_W - 40
        bh = 54
        gap = 14
        # Anchor buttons to bottom of screen
        bottom = Config.SCREEN_HEIGHT - 20
        y5 = bottom - bh
        y4 = y5 - bh - gap
        y3 = y4 - bh - gap
        y2 = y3 - bh - gap
        y1 = y2 - bh - gap
        theme = Config.THEME
        return [
            Button("Тренировка",              bx, y1, bw, bh),
            Button("Головоломка",              bx, y2, bw, bh),
            Button("Против компьютера",        bx, y3, bw, bh),
            Button(self._diff_label(),         bx, y4, bw, bh,
                   colors=((100, 80, 180), (140, 110, 220))),
            Button("Отменить ход",             bx, y5, bw, bh,
                   colors=(theme.btn_danger, theme.btn_danger_hover)),
        ]

    def _diff_label(self) -> str:
        return f"Сложность: {self._game.difficulty.label}"

    def _refresh_diff_button(self) -> None:
        """Update difficulty button text after cycling."""
        btn = self._buttons[3]
        btn.text = self._diff_label()
        btn._label = btn._font.render(btn.text, True, Config.THEME.white)

    # ------------------------------------------------------------------
    #  Event handling
    # ------------------------------------------------------------------
    def _handle_events(self) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                self._on_click(ev.pos)

    def _on_click(self, pos: tuple[int, int]) -> None:
        btn_train, btn_puzzle, btn_comp, btn_diff, btn_undo = self._buttons

        if btn_train.contains(pos):
            self._game.start_training()
        elif btn_puzzle.contains(pos):
            self._game.start_puzzle()
        elif btn_comp.contains(pos):
            self._game.start_vs_computer()
        elif btn_diff.contains(pos):
            diff = self._game.cycle_difficulty()
            self._refresh_diff_button()
            self._game.set_message(f"Сложность: {diff.label}")
        elif btn_undo.contains(pos):
            self._game.undo_move()
        elif pos[0] < Config.BOARD_SIZE and pos[1] < Config.BOARD_SIZE:
            self._game.process_click(pos)

    # ------------------------------------------------------------------
    #  Main loop
    # ------------------------------------------------------------------
    def run(self) -> None:
        while True:
            dt = self._clock.tick(Config.FPS) / 1000.0

            self._handle_events()

            # Button hover
            mouse = pygame.mouse.get_pos()
            for btn in self._buttons:
                btn.update_hover(mouse)

            # AI turn
            if self._game.is_computer_turn:
                pygame.time.wait(Config.AI_DELAY_MS)
                self._game.computer_move()

            # Update state
            self._game.anim.update()
            self._game.update_timers(dt)

            # Render
            self._screen.fill(Config.THEME.bg_dark)
            self._board_renderer.draw(self._game)
            self._panel_renderer.draw(self._game)
            for btn in self._buttons:
                btn.draw(self._screen)

            pygame.display.flip()
