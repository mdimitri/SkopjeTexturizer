"""Run the app together with the library explorer.

    .venv\\Scripts\\python.exe -m backend.grammar.explorer [--port 8011]

Then open http://127.0.0.1:8011/static/grammar/explorer.html
"""
import argparse

import uvicorn

from ..main import app
from .api import router

app.include_router(router)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8011)
    port = parser.parse_args().port
    print(f"Library explorer: http://127.0.0.1:{port}/static/grammar/explorer.html")
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
