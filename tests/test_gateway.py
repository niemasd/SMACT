#! /usr/bin/env python3
import pytest
from fastapi.testclient import TestClient

from server.hintless_gateway import create_app


def test_gateway_endpoints_and_lifespan_shutdown(tmp_path, monkeypatch):
    database = tmp_path / "database"
    database.mkdir()
    manifest = '{\"format_version\": 1, \"record_bytes\": 16}\n'
    (database / "manifest.json").write_text(manifest, encoding="utf-8")
    (database / "nodes.dmp").write_text("1\t| 1\t| no rank\t|\n", encoding="utf-8")

    class MockWorker:
        def __init__(self, command, cwd=None):
            self.cwd = tmp_path / "mock-worker"
            self.cwd.mkdir()
            self.public_params_path = self.cwd / "pir_public_params.pb"
            self.public_params_path.write_bytes(b"mock-public-params")
            self.closed = False

        def query(self, request_bytes):
            return request_bytes[::-1]

        def close(self):
            self.closed = True

    monkeypatch.setattr("server.hintless_gateway.Worker", MockWorker)
    app = create_app(
        database_dir=database,
        worker_command=["mock-worker"],
        allowed_origins=["http://127.0.0.1:8000"],
    )

    with TestClient(app) as client:
        manifest_response = client.get("/manifest")
        assert manifest_response.status_code == 200
        assert manifest_response.text == manifest

        taxonomy_response = client.get("/taxonomy")
        assert taxonomy_response.status_code == 200
        assert b"no rank" in taxonomy_response.content

        params_response = client.get("/pir/public-params")
        assert params_response.status_code == 200
        assert params_response.content == b"mock-public-params"

        query_response = client.post("/pir/query", content=b"\x01\x02\xff")
        assert query_response.status_code == 200
        assert query_response.content == b"\xff\x02\x01"

    # TestClient runs the FastAPI lifespan shutdown on context exit.
    assert app.state.worker.closed is True
