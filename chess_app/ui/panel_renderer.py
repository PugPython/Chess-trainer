"""Side panel renderer — mode, difficulty, timers, captures, messages, history."""

from __future__ import annotations

import chess
import pygame

from chess_app.config import Config
from chess_app.engine.game import ChessGame, GameMode
from chess_app.ui.fonts import FontManager


_MODE_LABELS: dict[GameMode, str] = {
    GameMode.TRAINING: "Тренировка",
    GameMode.PUZZLE: "Головоломка",
    GameMode.COMPUTER: "Против ПК",
}

# Piece symbols for captured display (sorted by value)
_CAPTURE_ORDER = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT, chess.PAWN]
_WHITE_SYMBOLS = {
    chess.PAWN: "\u2659", chess.KNIGHT: "\u2658", chess.BISHOP: "\u2657",
    chess.ROOK: "\u2656", chess.QUEEN: "\u2655",
}
_BLACK_SYMBOLS = {
    chess.PAWN: "\u265F", chess.KNIGHT: "\u265E", chess.BISHOP: "\u265D",
    chess.ROOK: "\u265C", chess.QUEEN: "\u265B",
}


class PanelRenderer:
    """Draws the information panel to the right of the board."""

    __slots__ = ("_screen", "_fonts")

    def __init__(self, screen: pygame.Surface, fonts: FontManager) -> None:
        self._screen = screen
        self._fonts = fonts

    # ------------------------------------------------------------------
    #  Public
    # ------------------------------------------------------------------
    def draw(self, game: ChessGame) -> None:
        px = Config.INFO_PANEL_X
        pw = Config.INFO_PANEL_W
        theme = Config.THEME

        # Panel background
        panel = pygame.Rect(px, 0, pw, Config.SCREEN_HEIGHT)
        pygame.draw.rect(self._screen, theme.panel_bg, panel)
        pygame.draw.line(
            self._screen, theme.board_border,
            (px, 0), (px, Config.SCREEN_HEIGHT), 3,
        )

        x = px + 24
        self._draw_mode_label(game, x)
        self._draw_turn(game.board, x)

        if game.mode != GameMode.PUZZLE:
            self._draw_timers(game, x, 108)

        self._draw_message(game, x)

        if game.mode == GameMode.PUZZLE:
            surf = self._fonts["md"].render(
                f"Счёт: {game.score} / {game.total}", True, theme.success,
            )
            self._screen.blit(surf, (x, 155))

        if game.board.is_game_over():
            y_offset = 300 if game.mode != GameMode.PUZZLE else 210
            self._draw_game_over(game.board, x, y_offset)

        # Captured pieces
        self._draw_captured(game, x, 300)

        # Move history
        self._draw_move_history(game.move_history, x, 400)

    # ------------------------------------------------------------------
    #  Sections
    # ------------------------------------------------------------------
    def _draw_mode_label(self, game: ChessGame, x: int) -> None:
        theme = Config.THEME
        label = _MODE_LABELS[game.mode]
        if game.mode == GameMode.COMPUTER:
            label += f"  [{game.difficulty.label}]"
        lbl = self._fonts["lg"].render(label, True, theme.info)
        self._screen.blit(lbl, (x, 20))
        pygame.draw.line(
            self._screen, theme.card_bg,
            (Config.INFO_PANEL_X + 10, 62),
            (Config.SCREEN_WIDTH - 10, 62), 2,
        )

    def _draw_turn(self, board: chess.Board, x: int) -> None:
        if board.is_game_over():
            return
        theme = Config.THEME
        if board.turn == chess.WHITE:
            text, color = "Белые ходят", theme.info
        else:
            text, color = "Чёрные ходят", (200, 160, 255)

        lbl = self._fonts["md"].render(text, True, color)
        bg = pygame.Rect(x - 8, 70, lbl.get_width() + 16, lbl.get_height() + 10)
        pygame.draw.rect(self._screen, theme.card_bg, bg, border_radius=7)
        self._screen.blit(lbl, (x, 75))

    def _draw_timers(self, game: ChessGame, x: int, y: int) -> None:
        theme = Config.THEME
        px = Config.INFO_PANEL_X
        pw = Config.INFO_PANEL_W
        is_over = game.board.is_game_over()

        # White timer
        w_active = game.board.turn == chess.WHITE and not is_over
        if game.white_timer.expired:
            bg_w, fg_w = (180, 40, 40), theme.white
        elif w_active:
            bg_w, fg_w = theme.btn_primary, theme.white
        else:
            bg_w, fg_w = (60, 60, 80), (120, 120, 140)

        self._draw_timer_bar(
            pygame.Rect(px + 10, y, pw - 20, 56),
            f"Белые: {game.white_timer.format()}", bg_w, fg_w,
        )

        # Black timer
        b_active = game.board.turn == chess.BLACK and not is_over
        if game.black_timer.expired:
            bg_b, fg_b = (180, 40, 40), theme.white
        elif b_active:
            bg_b, fg_b = (120, 160, 100), theme.white
        else:
            bg_b, fg_b = (50, 50, 70), (100, 100, 120)

        self._draw_timer_bar(
            pygame.Rect(px + 10, y + 66, pw - 20, 56),
            f"Чёрные: {game.black_timer.format()}", bg_b, fg_b,
        )

    def _draw_timer_bar(
        self,
        rect: pygame.Rect,
        text: str,
        bg: tuple[int, int, int],
        fg: tuple[int, int, int],
    ) -> None:
        pygame.draw.rect(self._screen, bg, rect, border_radius=8)
        border = (min(255, bg[0] + 30), min(255, bg[1] + 30), min(255, bg[2] + 30))
        pygame.draw.rect(self._screen, border, rect, 2, border_radius=8)
        surf = self._fonts["timer"].render(text, True, fg)
        self._screen.blit(surf, surf.get_rect(center=rect.center))

    def _draw_message(self, game: ChessGame, x: int) -> None:
        if not game.message or game.message_expired:
            return
        theme = Config.THEME
        msg_top = 240 if game.mode != GameMode.PUZZLE else 95
        card = pygame.Rect(Config.INFO_PANEL_X + 10, msg_top, Config.INFO_PANEL_W - 20, 50)
        pygame.draw.rect(self._screen, theme.card_bg, card, border_radius=8)
        surf = self._fonts["sm"].render(game.message[:50], True, game.message_color)
        self._screen.blit(surf, (x, msg_top + 15))

    def _draw_captured(self, game: ChessGame, x: int, y: int) -> None:
        """Draw captured pieces for both sides."""
        theme = Config.THEME

        # White captured (black pieces taken by white)
        w_text = self._format_captures(game.captured_white, _BLACK_SYMBOLS)
        b_text = self._format_captures(game.captured_black, _WHITE_SYMBOLS)

        if w_text or b_text:
            self._screen.blit(
                self._fonts["xs"].render("Взятые фигуры", True, (100, 100, 140)),
                (x, y),
            )
            if w_text:
                surf = self._fonts["sm"].render(w_text, True, (200, 200, 200))
                self._screen.blit(surf, (x, y + 22))
            if b_text:
                surf = self._fonts["sm"].render(b_text, True, (150, 150, 170))
                self._screen.blit(surf, (x, y + 44))

            # Material balance
            bal = game.material_balance
            if bal != 0:
                sign = "+" if bal > 0 else ""
                color = theme.success if bal > 0 else theme.error
                bal_text = f"{sign}{bal // 100:.0f}" if abs(bal) >= 100 else ""
                if bal_text:
                    surf = self._fonts["xs"].render(bal_text, True, color)
                    self._screen.blit(surf, (x + 350, y + (22 if bal > 0 else 44)))

    @staticmethod
    def _format_captures(pieces: list[int], symbols: dict[int, str]) -> str:
        if not pieces:
            return ""
        # Sort by value descending
        sorted_pieces = sorted(pieces, key=lambda p: Config.PIECE_VALUES.get(p, 0), reverse=True)
        return " ".join(symbols.get(p, "?") for p in sorted_pieces)

    def _draw_game_over(self, board: chess.Board, x: int, y: int) -> None:
        theme = Config.THEME
        card = pygame.Rect(Config.INFO_PANEL_X + 10, y, Config.INFO_PANEL_W - 20, 84)
        pygame.draw.rect(self._screen, theme.card_bg, card, border_radius=12)
        pygame.draw.rect(self._screen, theme.error, card, 3, border_radius=12)
        self._screen.blit(
            self._fonts["lg"].render("Игра окончена!", True, theme.error), (x, y + 12),
        )
        self._screen.blit(
            self._fonts["md"].render(f"Результат: {board.result()}", True, theme.success),
            (x, y + 50),
        )

    def _draw_move_history(self, history: list[str], x: int, y: int) -> None:
        theme = Config.THEME
        self._screen.blit(self._fonts["sm"].render("История ходов", True, theme.info), (x, y))
        pygame.draw.line(
            self._screen, theme.card_bg,
            (Config.INFO_PANEL_X + 10, y + 26),
            (Config.SCREEN_WIDTH - 10, y + 26), 2,
        )

        if not history:
            self._screen.blit(
                self._fonts["xs"].render("Ходов ещё нет.", True, (100, 100, 130)),
                (x, y + 36),
            )
            return

        # Group into move pairs (white, black)
        pairs = [
            (history[i], history[i + 1] if i + 1 < len(history) else "")
            for i in range(0, len(history), 2)
        ]
        row_h = 26
        visible_rows = 10
        visible = pairs[-visible_rows:]
        start_num = len(pairs) - len(visible) + 1

        for idx, (wm, bm) in enumerate(visible):
            num = start_num + idx
            ry = y + 34 + idx * row_h
            if idx % 2 == 0:
                bg = pygame.Rect(Config.INFO_PANEL_X + 10, ry - 2, Config.INFO_PANEL_W - 20, row_h)
                pygame.draw.rect(self._screen, theme.card_bg, bg)
            self._screen.blit(self._fonts["xs"].render(f"{num}.", True, (110, 110, 140)), (x, ry))
            self._screen.blit(self._fonts["xs"].render(wm, True, (230, 230, 230)), (x + 38, ry))
            self._screen.blit(self._fonts["xs"].render(bm, True, (170, 170, 190)), (x + 140, ry))
