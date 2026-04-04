#!/usr/bin/env python3
"""Quick launcher — run from project root: python run.py"""

from chess_app.__main__ import main
try:
    if __name__ == "__main__":
        main()

except: KeyboardInterrupt
