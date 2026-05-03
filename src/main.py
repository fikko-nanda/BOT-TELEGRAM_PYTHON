"""Entry point for the Telegram order bot."""

import logging

from src.bot import create_app


def main() -> None:
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)

    app = create_app()
    app.run_polling()


if __name__ == "__main__":
    main()
