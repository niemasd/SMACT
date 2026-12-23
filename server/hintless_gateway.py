#! /usr/bin/env python3
"""HTTP gateway for a persistent native HintlessPIR stdio worker."""
from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import tempfile
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware


class WorkerError(RuntimeError):
    """Raised when the native worker cannot complete a request."""


class Worker:
    def __init__(self, command: list[str], cwd: str | Path | None = None):
        self._temporary_cwd = cwd is None
        self.cwd = (
            Path(tempfile.mkdtemp(prefix="taxapir-hintless-"))
            if cwd is None
            else Path(cwd).resolve()
        )
        self.cwd.mkdir(parents=True, exist_ok=True)
        self.public_params_path = self.cwd / "pir_public_params.pb"
        if self.public_params_path.exists():
            self.public_params_path.unlink()

        self.lock = threading.Lock()
        try:
            self.proc = subprocess.Popen(
                command,
                cwd=str(self.cwd),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=None,
                text=True,
                bufsize=1,
            )
        except Exception:
            if self._temporary_cwd:
                shutil.rmtree(self.cwd, ignore_errors=True)
            raise

    def query(self, request_bytes: bytes) -> bytes:
        if not request_bytes:
            raise WorkerError("empty PIR request")
        with self.lock:
            if self.proc.poll() is not None:
                raise WorkerError("HintlessPIR worker is not running")
            try:
                assert self.proc.stdin is not None
                assert self.proc.stdout is not None
                self.proc.stdin.write(request_bytes.hex() + "\n")
                self.proc.stdin.flush()
                line = self.proc.stdout.readline().strip()
            except (BrokenPipeError, OSError) as exc:
                raise WorkerError("HintlessPIR worker communication failed") from exc

            if not line or line == "ERR":
                raise WorkerError("HintlessPIR worker returned an error")
            try:
                return bytes.fromhex(line)
            except ValueError as exc:
                raise WorkerError("HintlessPIR worker returned malformed hex") from exc

    def close(self) -> None:
        """Stop the child cleanly, escalating only if it does not exit."""
        if self.proc.poll() is None:
            try:
                if self.proc.stdin is not None:
                    self.proc.stdin.close()
            except OSError:
                pass

            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()

        for stream in (self.proc.stdin, self.proc.stdout):
            if stream is not None and not stream.closed:
                stream.close()

        if self._temporary_cwd:
            shutil.rmtree(self.cwd, ignore_errors=True)


def create_app(
    database_dir: str | Path,
    worker_command: list[str],
    worker_cwd: str | Path | None = None,
    allowed_origins: list[str] | None = None,
) -> FastAPI:
    """Create the API and its persistent worker.

    By default, the worker receives a unique temporary working directory so
    public parameters from another run cannot be reused accidentally.
    """
    database_path = Path(database_dir).resolve()
    manifest_path = database_path / "manifest.json"
    taxonomy_path = database_path / "nodes.dmp"
    if not manifest_path.is_file() or not taxonomy_path.is_file():
        raise FileNotFoundError(
            f"{database_path} must contain manifest.json and nodes.dmp"
        )

    manifest = manifest_path.read_text(encoding="utf-8")
    worker = Worker(worker_command, cwd=worker_cwd)

    if allowed_origins is None:
        configured = os.environ.get(
            "TAXAPIR_CORS_ORIGINS",
            "http://127.0.0.1:8000,http://localhost:8000",
        )
        allowed_origins = [
            origin.strip() for origin in configured.split(",") if origin.strip()
        ]

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            yield
        finally:
            await asyncio.to_thread(worker.close)

    app = FastAPI(title="TaxaPIR HintlessPIR gateway", lifespan=lifespan)
    app.state.worker = worker
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/manifest")
    def get_manifest():
        return Response(manifest, media_type="application/json")

    @app.get("/taxonomy")
    def get_taxonomy():
        return Response(
            taxonomy_path.read_bytes(),
            media_type="application/octet-stream",
        )

    @app.get("/pir/public-params")
    def public_params():
        path = worker.public_params_path
        if not path.is_file() or path.stat().st_size == 0:
            raise HTTPException(
                status_code=503,
                detail="PIR worker has not emitted public parameters",
            )
        return Response(
            path.read_bytes(),
            media_type="application/x-protobuf",
        )

    @app.post("/pir/query")
    async def query(request: Request):
        body = await request.body()
        try:
            response_bytes = await asyncio.to_thread(worker.query, body)
        except WorkerError as exc:
            raise HTTPException(
                status_code=503,
                detail="PIR worker could not complete the request",
            ) from exc
        return Response(
            response_bytes,
            media_type="application/x-protobuf",
        )

    return app
