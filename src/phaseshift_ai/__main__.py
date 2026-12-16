from __future__ import annotations

import argparse
import os
import secrets

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="PHASESHIFT local AI service")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("PHASESHIFT-AI may only bind to a loopback address.")

    token = os.environ.get("PHASESHIFT_AI_TOKEN")
    if not token:
        token = secrets.token_urlsafe(32)
        os.environ["PHASESHIFT_AI_TOKEN"] = token
        print(f"PHASESHIFT_AI_TOKEN={token}", flush=True)

    uvicorn.run("phaseshift_ai.api:app", host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
