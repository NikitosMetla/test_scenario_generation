from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

import httpx

_DOCUMENTS: list[tuple[str, str]] = [
    ("normatives_pipeline_monitoring.md", "normative"),
    ("component_leak_detection.md", "component"),
]
_POLL_ATTEMPTS = 60
_POLL_INTERVAL_S = 2.0


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"Missing required env var: {name}", file=sys.stderr)
        raise SystemExit(1)
    return value


async def _upload(
    client: httpx.AsyncClient, path: Path, doc_type: str
) -> dict[str, Any]:
    content = await asyncio.to_thread(path.read_bytes)
    files = {"file": (path.name, content, "text/markdown")}
    data = {"doc_type": doc_type, "source_name": path.name}
    response = await client.post("/api/v1/documents", files=files, data=data)
    response.raise_for_status()
    result: dict[str, Any] = response.json()
    return result


async def _wait_job(client: httpx.AsyncClient, job_id: str) -> str:
    for _ in range(_POLL_ATTEMPTS):
        response = await client.get(f"/api/v1/jobs/{job_id}")
        response.raise_for_status()
        payload = response.json()
        status = str(payload["status"])
        if status == "failed":
            print(f"  job {job_id} failed: {payload.get('error')}")
            return status
        if status == "succeeded":
            return status
        await asyncio.sleep(_POLL_INTERVAL_S)
    return "timeout"


async def main() -> int:
    base_url = _require_env("INDEXING_BASE_URL")
    api_key = _require_env("INTERNAL_API_KEY")
    fixtures_dir = Path(os.environ.get("FIXTURES_DIR", "/fixtures"))

    ok = True
    headers = {"X-Internal-API-Key": api_key}
    async with httpx.AsyncClient(
        base_url=base_url, headers=headers, timeout=30.0
    ) as client:
        for name, doc_type in _DOCUMENTS:
            result = await _upload(client, fixtures_dir / name, doc_type)
            status = str(result["status"])
            print(f"{name}: {status} (document_id={result['document_id']})")
            if status == "duplicate":
                continue
            final = await _wait_job(client, str(result["job_id"]))
            print(f"  job {result['job_id']}: {final}")
            if final != "succeeded":
                ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
