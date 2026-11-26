"""Integration tests for Snip TTL API."""

from __future__ import annotations

import time

from fastapi.testclient import TestClient

from app.database import SnippetDatabase
import app.main as main_module


def _make_client(tmp_path) -> TestClient:
    test_db = SnippetDatabase(str(tmp_path / "test_snippets.db"))
    main_module.db = test_db
    return TestClient(main_module.app)


def test_health_endpoint(tmp_path) -> None:
    with _make_client(tmp_path) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"


def test_create_read_and_delete_snippet(tmp_path) -> None:
    with _make_client(tmp_path) as client:
        create_res = client.post(
            "/snippets",
            json={
                "content": "print('hello')",
                "language": "python",
                "ttl_seconds": 60,
                "burn_after_read": False,
            },
        )
        assert create_res.status_code == 201
        snip_id = create_res.json()["id"]

        read_res = client.get(f"/snippets/{snip_id}")
        assert read_res.status_code == 200
        assert read_res.json()["content"] == "print('hello')"

        del_res = client.delete(f"/snippets/{snip_id}")
        assert del_res.status_code == 204

        missing_res = client.get(f"/snippets/{snip_id}")
        assert missing_res.status_code == 404


def test_burn_after_read_single_view(tmp_path) -> None:
    with _make_client(tmp_path) as client:
        create_res = client.post(
            "/snippets",
            json={
                "content": "top-secret-token",
                "language": "text",
                "ttl_seconds": 60,
                "burn_after_read": True,
            },
        )
        snip_id = create_res.json()["id"]

        first_read = client.get(f"/snippets/{snip_id}")
        assert first_read.status_code == 200
        assert first_read.json()["content"] == "top-secret-token"

        second_read = client.get(f"/snippets/{snip_id}")
        assert second_read.status_code == 404


def test_ttl_expiration_returns_410_gone(tmp_path) -> None:
    with _make_client(tmp_path) as client:
        create_res = client.post(
            "/snippets",
            json={
                "content": "ephemeral",
                "language": "text",
                "ttl_seconds": 1,
                "burn_after_read": False,
            },
        )
        snip_id = create_res.json()["id"]
        time.sleep(1.1)

        expired_res = client.get(f"/snippets/{snip_id}")
        assert expired_res.status_code == 410


def test_validation_errors(tmp_path) -> None:
    with _make_client(tmp_path) as client:
        bad_res = client.post(
            "/snippets",
            json={
                "content": "",
                "language": "INVALID LANG!",
                "ttl_seconds": 0,
            },
        )
        assert bad_res.status_code == 422
