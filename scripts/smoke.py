from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from typing import Any

import httpx
from websockets.asyncio.client import connect

_COMPONENT_ID = "leak-detection-balance"
_COMPONENT_DESCRIPTION = (
    "Модуль детектирования утечек по балансовому методу: сравнивает расход на "
    "входе и выходе участка трубопровода, вычисляет относительный дисбаланс "
    "расходов и формирует сигнал об утечке при устойчивом превышении порога."
)
_MANUAL_TEST = (
    "Сценарий: подтверждение сигнала утечки по дисбалансу.\n"
    "1. Подать на вход расход 1000 м3/ч, на выход 984 м3/ч (дисбаланс 1.6%).\n"
    "   Ожидание: сигнал не формируется до выдержки времени подтверждения.\n"
    "2. Удерживать дисбаланс 60 секунд.\n"
    "   Ожидание: модуль формирует предупреждение об утечке.\n"
    "3. Снизить дисбаланс до 1.0%.\n"
    "   Ожидание: сигнал снимается по гистерезису."
)
_TERMINAL = {"succeeded", "failed"}
_EVENT_TIMEOUT_S = 180.0


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        print(f"Missing required env var: {name}", file=sys.stderr)
        raise SystemExit(1)
    return value


def _ws_url(status_base_url: str, request_id: str, token: str) -> str:
    base = status_base_url.rstrip("/")
    if base.startswith("https://"):
        base = "wss://" + base[len("https://") :]
    elif base.startswith("http://"):
        base = "ws://" + base[len("http://") :]
    return f"{base}/ws/subscribe?request_id={request_id}&token={token}"


async def _post_generation(client: httpx.AsyncClient, body: dict[str, Any]) -> str:
    response = await client.post("/api/v1/generation", json=body)
    response.raise_for_status()
    return str(response.json()["request_id"])


async def _stream_events(ws_url: str) -> str:
    async with connect(ws_url) as websocket:
        while True:
            raw = await asyncio.wait_for(websocket.recv(), timeout=_EVENT_TIMEOUT_S)
            event = json.loads(raw)
            kind = str(event["kind"])
            print(f"  event: {kind} — {event.get('message', '')}")
            if kind in _TERMINAL:
                return kind


async def _fetch_result(client: httpx.AsyncClient, request_id: str) -> dict[str, Any]:
    response = await client.get(f"/api/v1/generation/{request_id}")
    response.raise_for_status()
    payload: dict[str, Any] = response.json()
    return payload


async def _run(
    client: httpx.AsyncClient, status_base: str, token: str, body: dict[str, Any]
) -> dict[str, Any] | None:
    request_id = await _post_generation(client, body)
    print(f"request_id: {request_id}")
    final = await _stream_events(_ws_url(status_base, request_id, token))
    print(f"final status: {final}")
    if final != "succeeded":
        return None
    result: dict[str, Any] | None = (await _fetch_result(client, request_id)).get(
        "result"
    )
    if not result:
        print("No result payload in GET /generation response.")
        return None
    return result


async def _run_mode1(
    client: httpx.AsyncClient, status_base: str, token: str
) -> int:
    print("mode 1: test cases")
    body = {
        "component_id": _COMPONENT_ID,
        "component_description": _COMPONENT_DESCRIPTION,
        "params": {"coverage": os.environ.get("SMOKE_COVERAGE", "all")},
        "initiator": "smoke",
    }
    result = await _run(client, status_base, token, body)
    if result is None:
        return 1
    test_cases = result["test_cases"]
    regimes = sorted({case["regime"] for case in test_cases})
    print(f"test_cases: {len(test_cases)}, regimes: {regimes}")
    print(f"summary: {result['summary']}")
    return 0


async def _run_mode2(
    client: httpx.AsyncClient, status_base: str, token: str
) -> int:
    print("mode 2: autotest")
    body = {
        "component_id": _COMPONENT_ID,
        "component_description": _COMPONENT_DESCRIPTION,
        "params": {
            "source_manual_test": _MANUAL_TEST,
            "target_language": os.environ.get("SMOKE_TARGET_LANGUAGE", "python"),
            "test_framework": os.environ.get("SMOKE_TEST_FRAMEWORK", "pytest"),
        },
        "initiator": "smoke",
    }
    result = await _run(client, status_base, token, body)
    if result is None:
        return 1
    auto_test_code = result.get("auto_test_code")
    if not auto_test_code:
        print("No auto_test_code in mode 2 result.")
        return 1
    print(f"test_framework: {result.get('test_framework')}")
    print(f"auto_test_code: {len(auto_test_code)} chars")
    return 0


async def main() -> int:
    agent_base = _require_env("AGENT_BASE_URL")
    status_base = _require_env("STATUS_BASE_URL")
    api_key = _require_env("INTERNAL_API_KEY")

    request_id_header = str(uuid.uuid4())
    print(f"X-Request-Id: {request_id_header}")
    headers = {
        "X-Internal-API-Key": api_key,
        "X-Request-Id": request_id_header,
    }
    async with httpx.AsyncClient(
        base_url=agent_base, headers=headers, timeout=30.0
    ) as client:
        code = await _run_mode1(client, status_base, api_key)
        if code != 0:
            return code
        if os.environ.get("SMOKE_MODE2"):
            code = await _run_mode2(client, status_base, api_key)
        return code


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
