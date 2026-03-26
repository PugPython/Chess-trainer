"""Chess board renderer — draws squares, pieces, overlays, coordinates."""

from __future__ import annotations

from typing import Optional

import chess
import pygame

from chess_app.config import Config
from chess_app.engine.animation import AnimationState
from chess_app.engine.game import ChessGame
from chess_app.ui.fonts import FontManager


class BoardRenderer:
    """Responsible only for drawing the chess board area."""

    __slots__ = ("_screen", "_fonts", "_ov_select", "_ov_last", "_ov_highlight")

    def __init__(self, screen: pygame.Surface, fonts: FontManager) -> None:
        self._screen = screen
        self._fonts = fonts

        sq = Config.SQUARE_SIZE
        theme = Config.THEME

        self._ov_select = self._make_overlay(sq, theme.select_overlay)
        self._ov_last = self._make_overlay(sq, theme.last_move_overlay)
        self._ov_highlight = self._make_overlay(sq, theme.highlight_overlay)

    # ------------------------------------------------------------------
    #  Public
    # ------------------------------------------------------------------
    def draw(self, game: ChessGame) -> None:
        self._draw_border()
        self._draw_squares()
        self._draw_last_move(game.last_move)
        self._draw_selection(game.selected, game.legal_moves, game.board)
        skip = game.anim.from_sq if game.anim.active else None
        self._draw_pieces(game.board, skip)
        if game.anim.active and game.anim.piece:
            self._draw_animated_piece(game.anim)
        self._draw_coordinates()

    # ------------------------------------------------------------------
    #  Board background
    # ------------------------------------------------------------------
    def _draw_border(self) -> None:
        rect = pygame.Rect(0, 0, Config.BOARD_SIZE, Config.BOARD_SIZE)
        pygame.draw.rect(self._screen, Config.THEME.board_border, rect, 8)

    def _draw_squares(self) -> None:
        sq = Config.SQUARE_SIZE
        theme = Config.THEME
        for r in range(8):
            for c in range(8):
                color = theme.light_square if (r + c) % 2 == 0 else theme.dark_square
                pygame.draw.rect(self._screen, color, pygame.Rect(c * sq, r * sq, sq, sq))

    # ------------------------------------------------------------------
    #  Overlays
    # ------------------------------------------------------------------
    def _draw_last_move(self, move: Optional[chess.Move]) -> None:
        if move is None:
            return
        sq = Config.SQUARE_SIZE
        for s in (move.from_square, move.to_square):
            c = chess.square_file(s)
            r = 7 - chess.square_rank(s)
            self._screen.blit(self._ov_last, (c * sq, r * sq))

    def _draw_selection(
        self,
        selected: Optional[chess.Square],
        legal_moves: list[chess.Move],
        board: chess.Board,
    ) -> None:
        if selected is None:
            return
        sq = Config.SQUARE_SIZE
        theme = Config.THEME

        # Highlight selected square
        sc = chess.square_file(selected)
        sr = 7 - chess.square_rank(selected)
        self._screen.blit(self._ov_select, (sc * sq, sr * sq))

        # Highlight legal destinations
        for mv in legal_moves:
            mc = chess.square_file(mv.to_square)
            mr = 7 - chess.square_rank(mv.to_square)
            cx = mc * sq + sq // 2
            cy = mr * sq + sq // 2
            if board.piece_at(mv.to_square):
                pygame.draw.circle(
                    self._screen, theme.capture_overlay, (cx, cy), sq // 2 - 2, 6
                )
            else:
                pygame.draw.circle(
                    self._screen, theme.highlight_overlay[:3], (cx, cy), sq // 4
                )

    # ------------------------------------------------------------------
    #  Pieces
    # ------------------------------------------------------------------
    def _draw_pieces(self, board: chess.Board, skip: Optional[chess.Square]) -> None:
        for s in chess.SQUARES:
            if s == skip:
                continue
            piece = board.piece_at(s)
            if piece:
                self._blit_piece(piece, chess.square_file(s), 7 - chess.square_rank(s))

    def _blit_piece(self, piece: chess.Piece, col: int, row: int) -> None:
        sq = Config.SQUARE_SIZE
        symbol = Config.PIECE_SYMBOLS[piece.symbol()]
        color = Config.THEME.white if piece.color else Config.THEME.black
        surf = self._fonts["piece"].render(symbol, True, color)
        cx = col * sq + sq // 2
        cy = row * sq + sq // 2
        self._screen.blit(surf, surf.get_rect(center=(cx, cy)))

    def _draw_animated_piece(self, anim: AnimationState) -> None:
        t = anim.progress
        sq = Config.SQUARE_SIZE

        ff = chess.square_file(anim.from_sq)
        fr = 7 - chess.square_rank(anim.from_sq)
        tf = chess.square_file(anim.to_sq)
        tr = 7 - chess.square_rank(anim.to_sq)

        x = int((ff + (tf - ff) * t) * sq + sq // 2)
        y = int((fr + (tr - fr) * t) * sq + sq // 2)

        symbol = Config.PIECE_SYMBOLS[anim.piece.symbol()]
        color = Config.THEME.white if anim.piece.color else Config.THEME.black
        surf = self._fonts["piece"].render(symbol, True, color)
        self._screen.blit(surf, surf.get_rect(center=(x, y)))

        if t >= 1.0:
            anim.stop()

    # ------------------------------------------------------------------
    #  Coordinates
    # ------------------------------------------------------------------
    def _draw_coordinates(self) -> None:
        sq = Config.SQUARE_SIZE
        theme = Config.THEME
        for i, f in enumerate("abcdefgh"):
            color = theme.dark_square if i % 2 == 0 else theme.light_square
            lbl = self._fonts["xs"].render(f, True, color)
            self._screen.blit(lbl, (i * sq + sq - 14, Config.BOARD_SIZE - 16))
        for r in range(8):
            color = theme.dark_square if r % 2 == 0 else theme.light_square
            lbl = self._fonts["xs"].render(str(8 - r), True, color)
            self._screen.blit(lbl, (4, r * sq + 4))

    # ------------------------------------------------------------------
    #  Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _make_overlay(size: int, color: tuple[int, int, int, int]) -> pygame.Surface:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        surf.fill(color)
        return surf
