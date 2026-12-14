"""Run the service: ``python -m handoff``."""

from __future__ import annotations

import argparse
import logging
import os

from .server import create_server


def main() -> None:
    parser = argparse.ArgumentParser(description="Shift Handoff Log service")
    parser.add_argument("--host", default=os.environ.get("HANDOFF_HOST", "127.0.0.1"))
    parser.add_argument(
        "--port", type=int, default=int(os.environ.get("HANDOFF_PORT", "8080"))
    )
    parser.add_argument(
        "--db", default=os.environ.get("HANDOFF_DB", "handoff.db"), help="SQLite file"
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    httpd = create_server(args.db, args.host, args.port)
    print(f"Shift Handoff Log listening on http://{args.host}:{args.port} (db: {args.db})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
