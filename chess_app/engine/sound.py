"""Sound effects manager — generates sounds procedurally via pygame.mixer."""

from __future__ import annotations

import io
import struct
import math

import pygame


def _generate_wav(freq: float, duration_ms: int, volume: float = 0.3,
                  fade_out: bool = True) -> bytes:
    """Generate a simple sine-wave WAV in memory."""
    sample_rate = 22050
    n_samples = int(sample_rate * duration_ms / 1000)
    samples = []
    for i in range(n_samples):
        t = i / sample_rate
        env = 1.0
        if fade_out:
            env = max(0.0, 1.0 - i / n_samples)
        val = volume * env * math.sin(2 * math.pi * freq * t)
        samples.append(int(val * 32767))

    buf = io.BytesIO()
    # WAV header
    data_size = n_samples * 2
    buf.write(b"RIFF")
    buf.write(struct.pack("<I", 36 + data_size))
    buf.write(b"WAVE")
    buf.write(b"fmt ")
    buf.write(struct.pack("<IHHIIHH", 16, 1, 1, sample_rate, sample_rate * 2, 2, 16))
    buf.write(b"data")
    buf.write(struct.pack("<I", data_size))
    for s in samples:
        buf.write(struct.pack("<h", max(-32768, min(32767, s))))
    buf.seek(0)
    return buf.read()


class SoundManager:
    """Manages game sound effects. Falls back silently if mixer unavailable."""

    def __init__(self) -> None:
        self._enabled = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._sounds = {
                "move":    pygame.mixer.Sound(buffer=_generate_wav(440, 80, 0.15)),
                "capture": pygame.mixer.Sound(buffer=_generate_wav(260, 120, 0.25)),
                "check":   pygame.mixer.Sound(buffer=_generate_wav(660, 150, 0.3)),
                "illegal": pygame.mixer.Sound(buffer=_generate_wav(150, 200, 0.2)),
                "end":     pygame.mixer.Sound(buffer=_generate_wav(330, 300, 0.25)),
            }
            self._enabled = True
        except Exception:
            pass

    def play(self, name: str) -> None:
        if self._enabled and name in self._sounds:
            self._sounds[name].play()
