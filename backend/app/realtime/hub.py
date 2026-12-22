"""In-memory rooms, presence and per-user connections. Single-process prototype."""

import asyncio


class Hub:
    def __init__(self) -> None:
        self.rooms: dict[tuple[str, str], dict] = {}
        self.loop: asyncio.AbstractEventLoop | None = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop

    async def join(self, ws, document_id: str, branch_id: str, user: dict,
                   case_id: str) -> None:
        room = self.rooms.setdefault((document_id, branch_id), {})
        room[ws] = {
            "user_id": user["id"], "name": user["name"], "case_id": case_id,
            "presence": None,
        }

    async def leave(self, ws, document_id: str, branch_id: str) -> None:
        key = (document_id, branch_id)
        room = self.rooms.get(key)
        if room is None:
            return
        room.pop(ws, None)
        if not room:
            self.rooms.pop(key, None)

    def update_presence(self, ws, document_id: str, branch_id: str, presence: dict) -> None:
        room = self.rooms.get((document_id, branch_id), {})
        if ws in room:
            room[ws]["presence"] = presence

    def presence(self, document_id: str, branch_id: str) -> list[dict]:
        room = self.rooms.get((document_id, branch_id), {})
        seen: dict[str, dict] = {}
        for entry in room.values():
            seen[entry["user_id"]] = {
                "user_id": entry["user_id"],
                "name": entry["name"],
                "block_id": (entry.get("presence") or {}).get("block_id"),
                "state": (entry.get("presence") or {}).get("state", "online"),
            }
        return list(seen.values())

    async def broadcast(self, document_id: str, branch_id: str, message: dict,
                        exclude=None) -> None:
        room = self.rooms.get((document_id, branch_id), {})
        for ws in list(room):
            if ws is exclude:
                continue
            try:
                await ws.send_json(message)
            except Exception:  # noqa: BLE001 - a closed socket must not stop the room
                room.pop(ws, None)

    async def send(self, ws, message: dict) -> None:
        try:
            await ws.send_json(message)
        except Exception:  # noqa: BLE001
            pass

    async def disconnect_user(self, user_id: str, case_id: str | None = None) -> None:
        for key, room in list(self.rooms.items()):
            for ws, entry in list(room.items()):
                if entry["user_id"] != user_id:
                    continue
                if case_id is not None and entry["case_id"] != case_id:
                    continue
                await self.send(ws, {"type": "access_revoked"})
                try:
                    await ws.close(code=4403)
                except Exception:  # noqa: BLE001
                    pass
                room.pop(ws, None)
            if not room:
                self.rooms.pop(key, None)

    def publish(self, document_id: str, branch_id: str, message: dict) -> None:
        """Thread-safe publish from sync services."""
        loop = self.loop
        if loop is None or not loop.is_running():
            return
        try:
            asyncio.run_coroutine_threadsafe(
                self.broadcast(document_id, branch_id, message), loop
            )
        except RuntimeError:
            pass

    def disconnect_user_threadsafe(self, user_id: str, case_id: str | None = None) -> None:
        loop = self.loop
        if loop is None or not loop.is_running():
            return
        try:
            asyncio.run_coroutine_threadsafe(
                self.disconnect_user(user_id, case_id), loop
            )
        except RuntimeError:
            pass


hub = Hub()
