"""Entry point for `python -m chess_app`."""

from chess_app.app import Application


def main() -> None:
    app = Application()
    app.run()


if __name__ == "__main__":
    main()
