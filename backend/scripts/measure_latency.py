"""Measure live edit latency between two WebSocket clients on one machine.

Start the backend first (`make backend` or uvicorn app.main:app --port 8000), then run:
    python scripts/measure_latency.py

Two seeded users (Arjun, Nisha) join the same document branch. Arjun sends 50 edits.
Nisha stamps the time when the matching remote_op arrives. Prints median and p95.
"""

import asyncio
import os
import platform
import statistics
import sys
import time
import uuid

import httpx

BASE_URL = os.environ.get("BASE_URL", "http://127.0.0.1:8000")
WS_URL = os.environ.get("WS_URL", "ws://127.0.0.1:8000")
ORIGIN = "http://localhost:3000"
OP_COUNT = 50


async def run() -> None:
    from websockets.asyncio.client import connect

    async with httpx.AsyncClient(base_url=BASE_URL) as http:
        arjun = httpx.AsyncClient(base_url=BASE_URL)
        nisha = httpx.AsyncClient(base_url=BASE_URL)
        try:
            r1 = await arjun.post(
                "/api/v1/auth/login",
                json={"email": "arjun@mehtarao.example", "password": "demo-arjun-3760"},
            )
            r2 = await nisha.post(
                "/api/v1/auth/login",
                json={"email": "nisha@mehtarao.example", "password": "demo-nisha-9415"},
            )
            assert r1.status_code == 200 and r2.status_code == 200, (r1.text, r2.text)
            cookie_a = r1.cookies.get("cw_session")
            cookie_n = r2.cookies.get("cw_session")
            assert cookie_a and cookie_n, "login cookies missing"
            docs = (await arjun.get("/api/v1/cases/case-sahyadri/documents")).json()["items"]
            doc_id = docs[0]["id"]
            detail = (await arjun.get(f"/api/v1/documents/{doc_id}")).json()
            branch_id = detail["branch"]["id"]
            head = detail["head_revision_id"]
            block = next(b for b in detail["blocks"] if b["type"] == "paragraph")
            block_id = block["id"]
            original = "".join(span["t"] for span in block["content"])
        finally:
            await arjun.aclose()
            await nisha.aclose()
            _ = http

    url = f"{WS_URL}/ws/documents/{doc_id}/branches/{branch_id}"
    headers_a = {"Cookie": f"cw_session={cookie_a}", "Origin": ORIGIN}
    headers_n = {"Cookie": f"cw_session={cookie_n}", "Origin": ORIGIN}
    async with connect(url, additional_headers=headers_a) as ws_a, connect(
        url, additional_headers=headers_n
    ) as ws_n:
        for ws in (ws_a, ws_n):
            await ws.send('{"type":"hello","client_id":"latency"}')
        for _ in range(4):
            try:
                message = await asyncio.wait_for(ws_a.recv(), timeout=1.0)
                if '"welcome"' in message:
                    break
            except TimeoutError:
                break
        for _ in range(4):
            try:
                message = await asyncio.wait_for(ws_n.recv(), timeout=1.0)
                if '"welcome"' in message:
                    break
            except TimeoutError:
                break

        async def drain_welcome(ws):
            while True:
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=0.2)
                except TimeoutError:
                    return
                if '"remote_op"' in raw or '"ack"' in raw:
                    return

        await drain_welcome(ws_a)
        await drain_welcome(ws_n)

        samples = []
        for index in range(OP_COUNT):
            op_id = f"lat-{index}-{uuid.uuid4().hex[:8]}"
            text_value = f"{original} (latency {index})"
            payload = (
                f'{{"type":"update_block","op_id":"{op_id}","base_revision_id":null,'
                f'"block_id":"{block_id}","payload":{{"text":{_json(text_value)}}},"client_id":"latency"}}'
            )
            sent = time.perf_counter()
            await ws_a.send(payload)
            while True:
                raw = await asyncio.wait_for(ws_n.recv(), timeout=5.0)
                if '"remote_op"' in raw and op_id in raw:
                    elapsed_ms = (time.perf_counter() - sent) * 1000
                    samples.append(elapsed_ms)
                    break
            while True:
                raw = await asyncio.wait_for(ws_a.recv(), timeout=5.0)
                if '"ack"' in raw and op_id in raw:
                    break

    samples.sort()
    median = statistics.median(samples)
    p95 = samples[max(0, int(len(samples) * 0.95) - 1)]
    print(
        f"Machine: {platform.node()} · {platform.platform()} · "
        f"Python {platform.python_version()}"
    )
    print(
        "Method: 2 WS clients on one machine, Arjun sends, "
        "Nisha receives remote_op, perf_counter"
    )
    print(f"Edits: {len(samples)} · median {median:.1f} ms · p95 {p95:.1f} ms")
    _ = head


def _json(value: str) -> str:
    import json

    return json.dumps(value)


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except Exception as exc:  # noqa: BLE001
        print(f"Latency measurement failed: {exc}")
        print("Start the backend on port 8000 and run reset first.")
        sys.exit(1)
