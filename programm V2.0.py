import pygame
import random
import chess
import sys
import time
from functools import lru_cache
from typing import List, Optional, Tuple, Dict

# ─────────────────────────────────────────────
#  КОНФИГУРАЦИЯ (все константы в одном месте)
# ─────────────────────────────────────────────

class Config:

    # Размеры окна
    SCREEN_WIDTH  = 1200
    SCREEN_HEIGHT = 800
    BOARD_SIZE    = 800
    SQUARE_SIZE   = BOARD_SIZE // 8
    INFO_PANEL_X  = BOARD_SIZE
    INFO_PANEL_W  = SCREEN_WIDTH - BOARD_SIZE

    # Общие цвета
    WHITE = (255, 255, 255)
    BLACK = (0,   0,   0)

    # Современная теневая палитра
    BG_DARK    = (15,  15,  25)   # Фон приложения
    BG_DARKER  = (8,   8,   14)
    PANEL_BG   = (25,  25,  40)   # Панель информации
    CARD_BG    = (40,  40,  62)   # Карточки
    CARD_HOVER = (50,  50,  75)
    SHADOW_DK  = (5,   5,   10)   # Глубокая тень

    # Доска - улучшенные цвета
    LIGHT_SQ = (210, 195, 170)   # Светлые клетки (теплозаемый тон)
    DARK_SQ  = (100, 85,  60)    # Тёмные клетки
    BOARD_BORDER = (45, 35, 25)  # Граница доски

    # Оверлеи с повышенной видимостью
    SELECT_OVERLAY    = (255, 240, 100, 180)     # Выбранный квадрат
    HIGHLIGHT_OVERLAY = (120, 220, 80, 160)      # Возможный ход
    CAPTURE_OVERLAY   = (220, 120, 80, 160)      # Захват
    LAST_MOVE_OVERLAY = (200, 210, 60, 140)      # Последний ход

    # UI-цвета - улучшенная палитра
    CLR_ERROR    = (235, 100, 100)    # Красный
    CLR_SUCCESS  = (100, 220, 100)    # Зелёный
    CLR_INFO     = (170, 200, 255)    # Светло-синий
    CLR_BTN      = (80,  140, 200)    # Кнопка (основной)
    CLR_BTN_HOV  = (120, 180, 255)    # Кнопка (hover)
    CLR_BTN_DARK = (50,  100, 160)    # Кнопка (темнее)
    CLR_UNDO     = (200, 80,  80)     # Отмена
    CLR_UNDO_HOV = (240, 120, 120)    # Отмена (hover)

    # Игровые параметры
    ANIM_DURATION  = 0.20
    DEFAULT_TIME_S = 5 * 60
    AI_DEPTH       = 2

    # Ценности фигур
    PIECE_VALUES = {
        chess.PAWN:   100,
        chess.KNIGHT: 320,
        chess.BISHOP: 330,
        chess.ROOK:   500,
        chess.QUEEN:  900,
        chess.KING:   20_000,
    }

    # Юникод-символы фигур
    PIECE_UNICODES = {
        "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
        "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚",
    }

    # Головоломки
    PUZZLES: List[Tuple[str, Optional[str]]] = [
        ("8/8/8/8/3k4/8/3R4/8 w - - 0 1",                                "Rd4"),
        ("8/8/8/8/8/2K5/8/k7 w - - 0 1",                                 "Kb3"),
        ("r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4", None),
        ("r2qkbnr/ppp2ppp/2np4/4p3/2BPP3/5N2/PPP2PPP/RNBQK2R b KQkq d3 0 5",    None),
        ("8/8/8/8/8/8/6K1/4k2R w - - 0 1",                               "Rh1"),
        ("r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3",   None),
    ]


# ─────────────────────────────────────────────
#  ДВИЖОК ИИ (минимакс с альфа-бета отсечением)
# ─────────────────────────────────────────────

class AIEngine:

    def __init__(self, depth: int = Config.AI_DEPTH) -> None:
        self.depth = depth
        self._eval_cache: Dict[str, int] = {}

    def evaluate(self, board: chess.Board) -> int:
        """Оценивает позицию на доске в очках (с кэшированием)."""
        # Быстрые проверки концов игры
        if board.is_checkmate():
            return -20_000 if board.turn == chess.WHITE else 20_000
        if board.is_stalemate() or board.is_insufficient_material():
            return 0

        # Попытка получить из кэша
        fen = board.fen()
        if fen in self._eval_cache:
            return self._eval_cache[fen]

        # Оптимизированная оценка: сразу суммируем при итерации
        score = 0
        board_state = board.board_state()
        for piece_type, piece_values in [
            (chess.PAWN, Config.PIECE_VALUES[chess.PAWN]),
            (chess.KNIGHT, Config.PIECE_VALUES[chess.KNIGHT]),
            (chess.BISHOP, Config.PIECE_VALUES[chess.BISHOP]),
            (chess.ROOK, Config.PIECE_VALUES[chess.ROOK]),
            (chess.QUEEN, Config.PIECE_VALUES[chess.QUEEN]),
        ]:
            white_pieces = len(board_state.pieces(piece_type, chess.WHITE))
            black_pieces = len(board_state.pieces(piece_type, chess.BLACK))
            score += piece_values * (white_pieces - black_pieces)

        self._eval_cache[fen] = score
        # Ограничиваем размер кэша
        if len(self._eval_cache) > 1000:
            self._eval_cache.clear()
        
        return score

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
        else:
            best = float("inf")
            for move in board.legal_moves:
                board.push(move)
                best = min(best, self._minimax(board, depth - 1, alpha, beta, True))
                board.pop()
                beta = min(beta, best)
                if beta <= alpha:
                    break
            return best

    def best_move(self, board: chess.Board) -> Optional[chess.Move]:
        """Возвращает лучший ход для чёрных (минимизирующий игрок)."""
        best_move: Optional[chess.Move] = None
        best_val = float("inf")

        for move in board.legal_moves:
            board.push(move)
            val = self._minimax(board, self.depth - 1, -float("inf"), float("inf"), True)
            board.pop()
            if val < best_val:
                best_val = val
                best_move = move

        return best_move


# ─────────────────────────────────────────────
#  СОСТОЯНИЕ АНИМАЦИИ
# ─────────────────────────────────────────────

class AnimationState:

    def __init__(self) -> None:
        self.active     = False
        self.piece: Optional[chess.Piece]  = None
        self.from_sq: Optional[chess.Square] = None
        self.to_sq:   Optional[chess.Square] = None
        self.start_time = 0.0

    def start(self, piece: chess.Piece, from_sq: chess.Square, to_sq: chess.Square) -> None:
        self.active     = True
        self.piece      = piece
        self.from_sq    = from_sq
        self.to_sq      = to_sq
        self.start_time = time.time()

    def stop(self) -> None:
        self.active = False

    @property
    def progress(self) -> float:
        """Возвращает прогресс анимации от 0.0 до 1.0."""
        elapsed = time.time() - self.start_time
        return min(1.0, elapsed / Config.ANIM_DURATION)

    def update(self) -> None:
        """Останавливает анимацию, когда она завершена."""
        if self.active and self.progress >= 1.0:
            self.stop()


# ─────────────────────────────────────────────
#  ТАЙМЕР ИГРОКА
# ─────────────────────────────────────────────

class PlayerTimer:

    def __init__(self, seconds: float = Config.DEFAULT_TIME_S) -> None:
        self.time_left = seconds

    def tick(self, dt: float) -> None:
        self.time_left = max(0.0, self.time_left - dt)

    def reset(self) -> None:
        self.time_left = float(Config.DEFAULT_TIME_S)

    @property
    def is_expired(self) -> bool:
        return self.time_left <= 0

    def format(self) -> str:
        s = int(self.time_left)
        return f"{s // 60:02d}:{s % 60:02d}"


# ─────────────────────────────────────────────
#  КНОПКА
# ─────────────────────────────────────────────

class Button:
    def __init__(
        self,
        text: str,
        x: int, y: int, w: int, h: int,
        color: Tuple[Tuple, Tuple] = (Config.CLR_BTN, Config.CLR_BTN_HOV),
        font: Optional[pygame.font.Font] = None,
    ) -> None:
        self.rect    = pygame.Rect(x, y, w, h)
        self.text    = text
        self.color   = color
        self.font    = font or pygame.font.SysFont("Arial", 18, bold=True)
        self.hovered = False
        # Кэшированный текст (предрендеренный)
        self._cached_label: Optional[pygame.Surface] = None
        self._render_cached_label()
        # Новое: переменная для гладкого hover эффекта
        self.hover_progress = 0.0

    def _render_cached_label(self) -> None:
        """Предрендеров текст один раз при создании."""
        self._cached_label = self.font.render(self.text, True, Config.WHITE)

    def draw(self, surface: pygame.Surface) -> None:
        # Гладкое увеличение прогресса hover
        if self.hovered and self.hover_progress < 1.0:
            self.hover_progress = min(1.0, self.hover_progress + 0.15)
        elif not self.hovered and self.hover_progress > 0.0:
            self.hover_progress = max(0.0, self.hover_progress - 0.15)

        base, hov = self.color
        # Интерполяция цвета при hover
        r = int(base[0] + (hov[0] - base[0]) * self.hover_progress)
        g = int(base[1] + (hov[1] - base[1]) * self.hover_progress)
        b = int(base[2] + (hov[2] - base[2]) * self.hover_progress)
        col = (r, g, b)

        # Две тени для глубины
        shadow_far = self.rect.move(4, 4)
        pygame.draw.rect(surface, Config.SHADOW_DK, shadow_far, border_radius=10)
        shadow_near = self.rect.move(2, 2)
        pygame.draw.rect(surface, (25, 25, 40), shadow_near, border_radius=10)
        
        # Основная кнопка
        pygame.draw.rect(surface, col, self.rect, border_radius=10)
        # Верхний блик для 3D эффекта
        highlight_rect = pygame.Rect(self.rect.x + 2, self.rect.y + 2, 
                                      self.rect.width - 4, self.rect.height // 3)
        pygame.draw.rect(surface, tuple(min(255, c + 30) for c in col), 
                        highlight_rect, border_radius=8)
        # Светлая граница
        pygame.draw.rect(surface, tuple(min(255, c + 60) for c in col), 
                        self.rect, 2, border_radius=10)

        # Отрендеренный текст
        surface.blit(self._cached_label, self._cached_label.get_rect(center=self.rect.center))

    def check(self, pos: Tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)

    def set_hover(self, pos: Tuple[int, int]) -> None:
        self.hovered = self.check(pos)


# ─────────────────────────────────────────────
#  РЕНДЕРЕР ДОСКИ
# ─────────────────────────────────────────────

class BoardRenderer:
    """
    Отвечает только за отрисовку шахматной доски.
    Принцип единой ответственности: ChessGame больше не рисует сам себя.
    """

    def __init__(self, screen: pygame.Surface, fonts: dict) -> None:
        self.screen = screen
        self.fonts  = fonts
        # Предварительно создаём оверлеи для оптимизации
        self._overlay_select = pygame.Surface((Config.SQUARE_SIZE, Config.SQUARE_SIZE), pygame.SRCALPHA)
        self._overlay_select.fill(Config.SELECT_OVERLAY)
        self._overlay_last_move = pygame.Surface((Config.SQUARE_SIZE, Config.SQUARE_SIZE), pygame.SRCALPHA)
        self._overlay_last_move.fill(Config.LAST_MOVE_OVERLAY)
        self._overlay_highlight = pygame.Surface((Config.SQUARE_SIZE, Config.SQUARE_SIZE), pygame.SRCALPHA)
        self._overlay_highlight.fill(Config.HIGHLIGHT_OVERLAY)

    def draw(self, game: "ChessGame") -> None:
        self._draw_board_border()
        self._draw_squares()
        self._draw_last_move(game.last_move)
        self._draw_selection(game.selected, game.legal_moves, game.board)
        self._draw_pieces(game.board, game.anim.from_sq if game.anim.active else None)
        if game.anim.active and game.anim.piece:
            self._draw_animated_piece(game.anim)
        self._draw_coordinates()

    def _draw_board_border(self) -> None:
        """Отрисовка красивой границы доски."""
        border_rect = pygame.Rect(0, 0, Config.BOARD_SIZE, Config.BOARD_SIZE)
        pygame.draw.rect(self.screen, Config.BOARD_BORDER, border_rect, 8)

    def _draw_squares(self) -> None:
        sq = Config.SQUARE_SIZE
        for r in range(8):
            for c in range(8):
                col = Config.LIGHT_SQ if (r + c) % 2 == 0 else Config.DARK_SQ
                pygame.draw.rect(self.screen, col, pygame.Rect(c * sq, r * sq, sq, sq))

    def _draw_last_move(self, last_move: Optional[chess.Move]) -> None:
        if last_move is None:
            return
        for s in (last_move.from_square, last_move.to_square):
            c = chess.square_file(s); r = 7 - chess.square_rank(s)
            self.screen.blit(self._overlay_last_move, (c * Config.SQUARE_SIZE, r * Config.SQUARE_SIZE))

    def _draw_selection(
        self,
        selected: Optional[chess.Square],
        legal_moves: List[chess.Move],
        board: chess.Board,
    ) -> None:
        if selected is None:
            return
        sq = Config.SQUARE_SIZE

        sc = chess.square_file(selected); sr = 7 - chess.square_rank(selected)
        self.screen.blit(self._overlay_select, (sc * sq, sr * sq))

        for mv in legal_moves:
            mc = chess.square_file(mv.to_square)
            mr = 7 - chess.square_rank(mv.to_square)
            cx = mc * sq + sq // 2
            cy = mr * sq + sq // 2
            if board.piece_at(mv.to_square):
                # Захват - используем другой цвет
                pygame.draw.circle(self.screen, Config.CAPTURE_OVERLAY, (cx, cy), sq // 2 - 2, 6)
            else:
                # Обычный ход - внутренний кружок
                pygame.draw.circle(self.screen, Config.HIGHLIGHT_OVERLAY[:3], (cx, cy), sq // 4)

    def _draw_pieces(
        self,
        board: chess.Board,
        skip_square: Optional[chess.Square],
    ) -> None:
        for s in chess.SQUARES:
            if s == skip_square:
                continue
            piece = board.piece_at(s)
            if piece:
                self._blit_piece(piece, chess.square_file(s), 7 - chess.square_rank(s))

    def _blit_piece(self, piece: chess.Piece, col: int, row: int) -> None:
        sq     = Config.SQUARE_SIZE
        symbol = Config.PIECE_UNICODES[piece.symbol()]
        color  = Config.WHITE if piece.color else Config.BLACK
        surf   = self.fonts["piece"].render(symbol, True, color)
        cx = col * sq + sq // 2
        cy = row * sq + sq // 2
        self.screen.blit(surf, surf.get_rect(center=(cx, cy)))

    def _draw_animated_piece(self, anim: AnimationState) -> None:
        t  = anim.progress
        sq = Config.SQUARE_SIZE
        ff = chess.square_file(anim.from_sq); fr = 7 - chess.square_rank(anim.from_sq)
        tf = chess.square_file(anim.to_sq);   tr = 7 - chess.square_rank(anim.to_sq)

        x = int((ff + (tf - ff) * t) * sq + sq // 2)
        y = int((fr + (tr - fr) * t) * sq + sq // 2)

        symbol = Config.PIECE_UNICODES[anim.piece.symbol()]
        color  = Config.WHITE if anim.piece.color else Config.BLACK
        surf   = self.fonts["piece"].render(symbol, True, color)
        self.screen.blit(surf, surf.get_rect(center=(x, y)))

        if t >= 1.0:
            anim.stop()

    def _draw_coordinates(self) -> None:
        sq = Config.SQUARE_SIZE
        for i, f in enumerate("abcdefgh"):
            col = Config.DARK_SQ if i % 2 == 0 else Config.LIGHT_SQ
            lbl = self.fonts["xs"].render(f, True, col)
            self.screen.blit(lbl, (i * sq + sq - 14, Config.BOARD_SIZE - 16))
        for r in range(8):
            col = Config.DARK_SQ if r % 2 == 0 else Config.LIGHT_SQ
            lbl = self.fonts["xs"].render(str(8 - r), True, col)
            self.screen.blit(lbl, (4, r * sq + 4))


# ─────────────────────────────────────────────
#  РЕНДЕРЕР БОКОВОЙ ПАНЕЛИ
# ─────────────────────────────────────────────

class PanelRenderer:
    """Отрисовка информационной панели справа от доски."""

    def __init__(self, screen: pygame.Surface, fonts: dict) -> None:
        self.screen = screen
        self.fonts  = fonts

    def draw(self, game: "ChessGame") -> None:
        px = Config.INFO_PANEL_X
        pw = Config.INFO_PANEL_W
        panel = pygame.Rect(px, 0, pw, Config.SCREEN_HEIGHT)
        # Градиент-подобный фон
        pygame.draw.rect(self.screen, Config.PANEL_BG, panel)
        pygame.draw.line(self.screen, Config.BOARD_BORDER, (px, 0), (px, Config.SCREEN_HEIGHT), 3)

        x = px + 20
        self._draw_mode_label(game.mode, x)
        self._draw_turn(game.board, x)

        if game.mode != "puzzle":
            self._draw_timers(game, x, 88)

        self._draw_message(game, x)

        if game.mode == "puzzle":
            sc = self.fonts["md"].render(f"Счёт: {game.score} / {game.total}", True, Config.CLR_SUCCESS)
            self.screen.blit(sc, (x, 130))

        if game.board.is_game_over():
            self._draw_game_over(game.board, x, 244 if game.mode != "puzzle" else 175)

        self._draw_move_history(game.move_history, x, 330)

    def _draw_mode_label(self, mode: str, x: int) -> None:
        labels = {
            "human":    "Тренировка",
            "puzzle":   "Головоломка",
            "computer": "Против ПК",
        }
        lbl = self.fonts["lg"].render(labels[mode], True, Config.CLR_INFO)
        self.screen.blit(lbl, (x, 16))
        # Красивая разделительная линия
        pygame.draw.line(self.screen, Config.CARD_BG,
                         (Config.INFO_PANEL_X + 10, 50), (Config.SCREEN_WIDTH - 10, 50), 2)

    def _draw_turn(self, board: chess.Board, x: int) -> None:
        if not board.is_game_over():
            text  = "Белые ходят" if board.turn == chess.WHITE else "Чёрные ходят"
            color = Config.CLR_INFO if board.turn == chess.WHITE else (200, 160, 255)
            lbl = self.fonts["md"].render(text, True, color)
            # Добавляем фон для текста
            bg_rect = pygame.Rect(x - 8, 58, lbl.get_width() + 16, lbl.get_height() + 8)
            pygame.draw.rect(self.screen, Config.CARD_BG, bg_rect, border_radius=6)
            self.screen.blit(lbl, (x, 62))

    def _draw_timers(self, game: "ChessGame", x: int, y: int) -> None:
        w_active = game.board.turn == chess.WHITE and not game.board.is_game_over()
        b_active = game.board.turn == chess.BLACK and not game.board.is_game_over()
        pw = Config.INFO_PANEL_W
        px = Config.INFO_PANEL_X

        # Белые
        if game.white_timer.is_expired:
            wbg, wfg = (180, 40, 40), Config.WHITE
        elif w_active:
            wbg, wfg = Config.CLR_BTN, Config.WHITE
        else:
            wbg, wfg = (60, 60, 80), (120, 120, 140)
        
        wr = pygame.Rect(px + 10, y, pw - 20, 45)
        pygame.draw.rect(self.screen, wbg, wr, border_radius=8)
        pygame.draw.rect(self.screen, tuple(min(255, c + 30) for c in wbg), wr, 2, border_radius=8)
        ws = self.fonts["timer"].render(f"Белые: {game.white_timer.format()}", True, wfg)
        self.screen.blit(ws, ws.get_rect(center=wr.center))

        # Чёрные
        if game.black_timer.is_expired:
            bbg, bfg = (180, 40, 40), Config.WHITE
        elif b_active:
            bbg, bfg = (120, 160, 100), Config.WHITE
        else:
            bbg, bfg = (50, 50, 70), (100, 100, 120)
        
        br = pygame.Rect(px + 10, y + 50, pw - 20, 45)
        pygame.draw.rect(self.screen, bbg, br, border_radius=8)
        pygame.draw.rect(self.screen, tuple(min(255, c + 30) for c in bbg), br, 2, border_radius=8)
        bs = self.fonts["timer"].render(f"Чёрные: {game.black_timer.format()}", True, bfg)
        self.screen.blit(bs, bs.get_rect(center=br.center))

    def _draw_message(self, game: "ChessGame", x: int) -> None:
        msg_top = 190 if game.mode != "puzzle" else 80
        # Используем кэшированное время вместо постоянного вызова get_ticks()
        if game.message and not game.message_expired:
            card = pygame.Rect(Config.INFO_PANEL_X + 10, msg_top, Config.INFO_PANEL_W - 20, 42)
            pygame.draw.rect(self.screen, Config.CARD_BG, card, border_radius=6)
            surf = self.fonts["sm"].render(game.message[:45], True, game.message_color)
            self.screen.blit(surf, (x, msg_top + 12))

    def _draw_game_over(self, board: chess.Board, x: int, y: int) -> None:
        card = pygame.Rect(Config.INFO_PANEL_X + 10, y, Config.INFO_PANEL_W - 20, 70)
        pygame.draw.rect(self.screen, Config.CARD_BG, card, border_radius=10)
        pygame.draw.rect(self.screen, Config.CLR_ERROR, card, 3, border_radius=10)
        self.screen.blit(self.fonts["lg"].render("Игра окончена!", True, Config.CLR_ERROR), (x, y + 10))
        self.screen.blit(self.fonts["md"].render(f"Результат: {board.result()}", True, Config.CLR_SUCCESS), (x, y + 40))

    def _draw_move_history(self, history: List[str], x: int, y: int) -> None:
        self.screen.blit(self.fonts["sm"].render("История ходов", True, Config.CLR_INFO), (x, y))
        pygame.draw.line(self.screen, Config.CARD_BG,
                         (Config.INFO_PANEL_X + 10, y + 22), (Config.SCREEN_WIDTH - 10, y + 22), 2)

        if not history:
            self.screen.blit(self.fonts["xs"].render("Ходов ещё нет.", True, (100, 100, 130)), (x, y + 30))
            return

        pairs = [(history[i], history[i + 1] if i + 1 < len(history) else "")
                 for i in range(0, len(history), 2)]
        visible   = pairs[-8:]
        start_num = len(pairs) - len(visible) + 1

        for idx, (wm, bm) in enumerate(visible):
            num = start_num + idx
            ry  = y + 27 + idx * 20
            if idx % 2 == 0:
                bg = pygame.Rect(Config.INFO_PANEL_X + 10, ry - 1, Config.INFO_PANEL_W - 20, 20)
                pygame.draw.rect(self.screen, Config.CARD_BG, bg)
            self.screen.blit(self.fonts["xs"].render(f"{num}.", True, (110, 110, 140)), (x,       ry))
            self.screen.blit(self.fonts["xs"].render(wm,        True, (230, 230, 230)), (x + 32,  ry))
            self.screen.blit(self.fonts["xs"].render(bm,        True, (170, 170, 190)), (x + 115, ry))


# ─────────────────────────────────────────────
#  ЛОГИКА ИГРЫ
# ─────────────────────────────────────────────

class ChessGame:
    """
    Только игровая логика — без отрисовки.
    Рисованием занимаются BoardRenderer и PanelRenderer.
    """

    def __init__(self, ai: AIEngine) -> None:
        self.ai           = ai
        self.mode         = "human"
        self.board        = chess.Board()
        self.selected: Optional[chess.Square]  = None
        self.legal_moves: List[chess.Move]     = []
        self.move_history: List[str]           = []
        self.message       = ""
        self.message_time  = 0
        self.message_color = Config.CLR_INFO
        self.message_expired = False
        self.computer_color = chess.BLACK
        self.puzzle_index: Optional[int] = None
        self.score = 0
        self.total = 0
        self.last_move: Optional[chess.Move] = None

        # Таймеры как отдельные объекты
        self.white_timer = PlayerTimer()
        self.black_timer = PlayerTimer()

        # Анимация как отдельный объект
        self.anim = AnimationState()

    # ── Сброс ──────────────────────────────────────────────────

    def _reset(self, board: Optional[chess.Board] = None) -> None:
        self.board        = board or chess.Board()
        self.selected     = None
        self.legal_moves  = []
        self.last_move    = None
        self.move_history = []
        self.anim.stop()
        self.white_timer.reset()
        self.black_timer.reset()

    # ── Режимы ─────────────────────────────────────────────────

    def start_training(self) -> None:
        self._reset()
        self.mode  = "human"
        self.score = self.total = 0
        self.set_message("Тренировка. Ход белых.")

    def start_puzzle(self) -> None:
        self.puzzle_index = random.randrange(len(Config.PUZZLES))
        fen, _ = Config.PUZZLES[self.puzzle_index]
        self._reset(chess.Board(fen))
        self.mode = "puzzle"
        self.set_message("Найдите лучший ход!")

    def start_vs_computer(self) -> None:
        self._reset()
        self.mode  = "computer"
        self.score = self.total = 0
        self.set_message("Вы — белые. Ваш ход!")

    # ── Вспомогательные ────────────────────────────────────────

    def set_message(self, text: str, error: bool = False, success: bool = False) -> None:
        self.message       = text
        self.message_time  = pygame.time.get_ticks()
        self.message_expired = False
        self.message_color = (
            Config.CLR_ERROR   if error   else
            Config.CLR_SUCCESS if success else
            Config.CLR_INFO
        )

    def get_square(self, pos: Tuple[int, int]) -> Optional[chess.Square]:
        x, y = pos
        if not (0 <= x < Config.BOARD_SIZE and 0 <= y < Config.BOARD_SIZE):
            return None
        return chess.square(x // Config.SQUARE_SIZE, 7 - y // Config.SQUARE_SIZE)

    # ── Ходы ───────────────────────────────────────────────────

    def make_move(self, from_sq: chess.Square, to_sq: chess.Square) -> Tuple[bool, str]:
        piece = self.board.piece_at(from_sq)
        promotion = None
        if piece and piece.piece_type == chess.PAWN:
            rank = chess.square_rank(to_sq)
            if (piece.color == chess.WHITE and rank == 7) or \
               (piece.color == chess.BLACK and rank == 0):
                promotion = chess.QUEEN

        move = chess.Move(from_sq, to_sq, promotion=promotion)
        if move not in self.board.legal_moves:
            return False, ""

        san = self.board.san(move)
        self.anim.start(piece, move.from_square, move.to_square)
        self.board.push(move)
        self.last_move = move
        self.move_history.append(san)
        return True, san

    def undo_move(self) -> None:
        if not self.board.move_stack:
            self.set_message("Нечего отменять.", error=True)
            return

        pops = 2 if (self.mode == "computer" and len(self.board.move_stack) >= 2) else 1
        for _ in range(pops):
            self.board.pop()
            if self.move_history:
                self.move_history.pop()

        self.last_move   = self.board.peek() if self.board.move_stack else None
        self.selected    = None
        self.legal_moves = []
        self.anim.stop()
        self.set_message("Ход отменён.")

    def process_player(self, pos: Tuple[int, int]) -> None:
        if self.board.is_game_over():
            return
        if self.mode == "computer" and self.board.turn == self.computer_color:
            return

        sq = self.get_square(pos)
        if sq is None:
            self.selected    = None
            self.legal_moves = []
            return

        piece = self.board.piece_at(sq)

        if self.selected is None:
            if piece and piece.color == self.board.turn:
                self.selected    = sq
                self.legal_moves = [m for m in self.board.legal_moves if m.from_square == sq]
        else:
            if piece and piece.color == self.board.turn:
                self.selected    = sq
                self.legal_moves = [m for m in self.board.legal_moves if m.from_square == sq]
                return

            ok, san = self.make_move(self.selected, sq)
            self.selected    = None
            self.legal_moves = []
            if ok:
                self._process_postmove(san)
            else:
                self.set_message("Недопустимый ход!", error=True)

    def _process_postmove(self, san_move: str) -> None:
        if self.board.is_game_over():
            self.set_message(f"Игра окончена! {self.board.result()}", success=True)
            return

        if self.mode == "puzzle":
            self.total += 1
            _, solution = Config.PUZZLES[self.puzzle_index]
            if solution:
                clean = lambda s: s.replace("+", "").replace("#", "").strip()
                if clean(san_move) == clean(solution):
                    self.score += 1
                    self.set_message("✓ Правильно! Следующая задача...", success=True)
                else:
                    self.set_message(f"✗ Неверно. Ответ: {solution}", error=True)
            else:
                self.set_message("Ход записан. Продолжайте.", success=True)
            self.start_puzzle()
        elif self.mode == "human":
            who = "Ход чёрных." if self.board.turn == chess.BLACK else "Ход белых."
            self.set_message(who)
        elif self.mode == "computer":
            self.set_message("Компьютер думает...")

    def computer_move(self) -> None:
        if self.board.is_game_over():
            return
        move = self.ai.best_move(self.board)
        if move is None:
            return
        san = self.board.san(move)
        piece = self.board.piece_at(move.from_square)
        self.anim.start(piece, move.from_square, move.to_square)
        self.board.push(move)
        self.last_move = move
        self.move_history.append(san)
        self.set_message(f"Компьютер: {san}")

    def update_timers(self, dt: float) -> None:
        if self.mode == "puzzle" or self.board.is_game_over() or self.anim.active:
            return
        if self.board.turn == chess.WHITE:
            self.white_timer.tick(dt)
        else:
            self.black_timer.tick(dt)


# ─────────────────────────────────────────────
#  ГЛАВНОЕ ПРИЛОЖЕНИЕ
# ─────────────────────────────────────────────

class Application:
    """
    Точка входа. Управляет главным циклом, экраном и кнопками.
    Раньше это был «голый» код в конце файла и в main().
    """

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((Config.SCREEN_WIDTH, Config.SCREEN_HEIGHT))
        pygame.display.set_caption("Шахматы")
        self.clock = pygame.time.Clock()

        self.fonts = self._load_fonts()

        self.game = ChessGame(ai=AIEngine())
        self.game.start_training()

        self.board_renderer = BoardRenderer(self.screen, self.fonts)
        self.panel_renderer = PanelRenderer(self.screen, self.fonts)
        self.buttons        = self._create_buttons()

    def _load_fonts(self) -> dict:
        def load_piece_font() -> pygame.font.Font:
            for name in ["Segoe UI Symbol", "DejaVu Sans", "Arial Unicode MS", "FreeSerif", None]:
                try:
                    return pygame.font.SysFont(name, Config.SQUARE_SIZE // 2)
                except Exception:
                    pass
            return pygame.font.Font(None, Config.SQUARE_SIZE // 2)

        return {
            "piece": load_piece_font(),
            "lg":    pygame.font.SysFont("Arial", 24, bold=True),
            "md":    pygame.font.SysFont("Arial", 19),
            "sm":    pygame.font.SysFont("Arial", 15),
            "xs":    pygame.font.SysFont("Arial", 13),
            "timer": pygame.font.SysFont("Arial", 28, bold=True),
        }

    def _create_buttons(self) -> List[Button]:
        bx = Config.INFO_PANEL_X + 20
        bw = Config.INFO_PANEL_W - 40
        bh = 46
        return [
            Button("♙  Тренировка",        bx, 502, bw, bh),
            Button("🧩  Головоломка",       bx, 556, bw, bh),
            Button("🤖  Против компьютера", bx, 610, bw, bh),
            Button("↩  Отменить ход",       bx, 664, bw, bh,
                   color=(Config.CLR_UNDO, Config.CLR_UNDO_HOV)),
        ]

    def _handle_events(self) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if self.buttons[0].check(ev.pos):
                    self.game.start_training()
                elif self.buttons[1].check(ev.pos):
                    self.game.start_puzzle()
                elif self.buttons[2].check(ev.pos):
                    self.game.start_vs_computer()
                elif self.buttons[3].check(ev.pos):
                    self.game.undo_move()
                elif ev.pos[0] < Config.BOARD_SIZE and ev.pos[1] < Config.BOARD_SIZE:
                    self.game.process_player(ev.pos)

    def run(self) -> None:
        while True:
            dt = self.clock.tick(60) / 1000.0

            self._handle_events()

            # Hover кнопок
            mouse_pos = pygame.mouse.get_pos()
            for b in self.buttons:
                b.set_hover(mouse_pos)

            # Ход ИИ
            g = self.game
            if (g.mode == "computer"
                    and g.board.turn == g.computer_color
                    and not g.board.is_game_over()
                    and not g.anim.active):
                pygame.time.wait(250)
                g.computer_move()

            # Обновление
            g.anim.update()
            g.update_timers(dt)

            # Отрисовка
            self.screen.fill((22, 22, 30))
            self.board_renderer.draw(g)
            self.panel_renderer.draw(g)
            for b in self.buttons:
                b.draw(self.screen)

            pygame.display.flip()


# ─────────────────────────────────────────────
#  ЗАПУСК
# ─────────────────────────────────────────────

if __name__ == "__main__":
    Application().run()
