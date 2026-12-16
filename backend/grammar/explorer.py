"""Kept for old habits: the building library is now part of the app. Run ``run.py`` and press "Building Library".

    .venv\\Scripts\\python.exe -m backend.grammar.explorer [--port 8011]
"""
import argparse

import uvicorn

from ..main import app


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8011)
    port = parser.parse_args().port
    print('The building library is now part of the app: start run.py and press "Building Library".')
    print(f"This command starts the same app at http://127.0.0.1:{port}")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
