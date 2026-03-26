"""Player countdown timer."""

from __future__ import annotations

from chess_app.config import Config


class PlayerTimer:
    """Per-player countdown clock."""

    __slots__ = ("_time_left",)

    def __init__(self, seconds: float | None = None) -> None:
        self._time_left = float(seconds or Config.DEFAULT_TIME_SEC)

    def tick(self, dt: float) -> None:
        self._time_left = max(0.0, self._time_left - dt)

    def reset(self, seconds: float | None = None) -> None:
        self._time_left = float(seconds or Config.DEFAULT_TIME_SEC)

    @property
    def expired(self) -> bool:
        return self._time_left <= 0

    @property
    def time_left(self) -> float:
        return self._time_left

    def format(self) -> str:
        s = int(self._time_left)
        return f"{s // 60:02d}:{s % 60:02d}"
