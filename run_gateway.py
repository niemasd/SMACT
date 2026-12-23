#! /usr/bin/env python3
"""Start the local HintlessPIR gateway using the checked-in Bazel worker."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import uvicorn
from server.hintless_gateway import create_app

ROOT = Path(__file__).resolve().parent
DEFAULT_WORKER = ROOT / "bazel-bin" / "hintless" / "native" / "pir_server_stdio"


def resolve_from_root(value: str) -> Path:
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (ROOT / path).resolve()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="build/multibucket")
    parser.add_argument("--worker", default=str(DEFAULT_WORKER))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()

    database_dir = resolve_from_root(args.database)
    worker_path = resolve_from_root(args.worker)
    manifest_path = database_dir / "manifest.json"
    if not manifest_path.is_file():
        parser.error(f"manifest not found: {manifest_path}")
    if not worker_path.is_file():
        parser.error(
            f"native worker not found: {worker_path}\n"
            "Build it with: bazel build //hintless/native:pir_server_stdio"
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    database_file = database_dir / manifest["database_file"]
    if not database_file.is_file():
        parser.error(f"database file not found: {database_file}")

    worker_command = [
        str(worker_path),
        str(database_file.resolve()),
        str(manifest["db_rows"]),
        str(manifest["db_cols"]),
        str(manifest["record_bytes"]),
    ]

    allowed_origins = [
        item.strip()
        for item in os.environ.get(
            "TAXAPIR_CORS_ORIGINS",
            "http://127.0.0.1:8000,http://localhost:8000",
        ).split(",")
        if item.strip()
    ]
    app = create_app(
        database_dir=database_dir,
        worker_command=worker_command,
        allowed_origins=allowed_origins,
    )
    print(
        f"TaxaPIR gateway on http://{args.host}:{args.port}; "
        f"database={database_dir}",
        flush=True,
    )
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
