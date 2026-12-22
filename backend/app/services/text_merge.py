"""Pure three-way text and block merge. Tokenises on whitespace only (keeps Devanagari)."""

import difflib
import re

_TOKEN = re.compile(r"\S+|\s+")


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(text or "")


def _hunks(base: list[str], other: list[str]) -> list[tuple[int, int, list[str]]]:
    matcher = difflib.SequenceMatcher(None, base, other, autojunk=False)
    return [
        (i1, i2, other[j1:j2])
        for tag, i1, i2, j1, j2 in matcher.get_opcodes()
        if tag != "equal"
    ]


def _overlaps(a: tuple[int, int, list[str]], b: tuple[int, int, list[str]]) -> bool:
    a1, a2, _ = a
    b1, b2, _ = b
    if a1 == a2 and b1 == b2:
        return a1 == b1
    if a1 == a2:
        return b1 <= a1 <= b2
    if b1 == b2:
        return a1 <= b1 <= a2
    return max(a1, b1) < min(a2, b2)


def _apply(base: list[str], hunks: list[tuple[int, int, list[str]]]) -> list[str]:
    result = list(base)
    for start, end, replacement in sorted(hunks, key=lambda h: (h[0], h[1]), reverse=True):
        result[start:end] = replacement
    return result


def merge_block_text(base: str, server: str, client: str) -> dict:
    """Three-way merge of one block's text.

    Returns {"clean": True, "text": merged} or {"clean": False, "text": None}.
    """
    if server == client:
        return {"clean": True, "text": server}
    if base == server:
        return {"clean": True, "text": client}
    if base == client:
        return {"clean": True, "text": server}
    base_tokens = tokens(base)
    server_hunks = _hunks(base_tokens, tokens(server))
    client_hunks = _hunks(base_tokens, tokens(client))
    for first in server_hunks:
        for second in client_hunks:
            if _overlaps(first, second):
                return {"clean": False, "text": None}
    merged = _apply(base_tokens, server_hunks + client_hunks)
    return {"clean": True, "text": "".join(merged)}


def _block_text(block: dict) -> str:
    return "".join(span.get("t", "") for span in block.get("content", []))


def _block_sig(block: dict) -> str:
    import json

    return json.dumps(
        {
            "content": block.get("content", []),
            "type": block.get("type"),
            "level": block.get("level"),
            "list": block.get("list"),
            "depth": block.get("depth"),
        },
        sort_keys=True,
    )


def _plain_block(template: dict, text: str) -> dict:
    block = {
        "id": template.get("id"),
        "type": template.get("type", "paragraph"),
        "content": [{"t": text}],
    }
    for key in ("level", "list", "depth"):
        if key in template:
            block[key] = template[key]
    return block


def merge_blocks_three_way(
    base: list[dict], ours: list[dict], theirs: list[dict], resolutions: dict | None = None
) -> dict:
    """Clause-by-clause three-way merge.

    Returns {"blocks": [...], "conflicts": [...]}. Unresolved conflicts stay in the
    list; a resolution needs choice ours/theirs/custom and a reason (checked by caller).
    """
    resolutions = resolutions or {}
    base_map = {b["id"]: b for b in base}
    ours_map = {b["id"]: b for b in ours}
    theirs_map = {b["id"]: b for b in theirs}
    base_ids = [b["id"] for b in base]
    conflicts: list[dict] = []
    decisions: dict[str, dict | None] = {}

    for block_id in base_ids:
        b = base_map[block_id]
        o = ours_map.get(block_id)
        t = theirs_map.get(block_id)
        b_sig, b_text = _block_sig(b), _block_text(b)
        if o is not None and t is not None:
            o_sig, t_sig = _block_sig(o), _block_sig(t)
            o_text, t_text = _block_text(o), _block_text(t)
            if o_sig == b_sig and t_sig == b_sig:
                decisions[block_id] = b
            elif o_sig == t_sig:
                decisions[block_id] = o
            elif o_sig == b_sig:
                decisions[block_id] = t
            elif t_sig == b_sig:
                decisions[block_id] = o
            else:
                merged = merge_block_text(b_text, o_text, t_text)
                if merged["clean"]:
                    decisions[block_id] = _plain_block(o, merged["text"])
                else:
                    conflicts.append(
                        {"block_id": block_id, "type": "text", "base_text": b_text,
                         "ours_text": o_text, "theirs_text": t_text}
                    )
                    decisions[block_id] = o
        elif o is None and t is not None:
            if _block_sig(t) == b_sig:
                decisions[block_id] = None
            else:
                conflicts.append(
                    {"block_id": block_id, "type": "delete_modify",
                     "base_text": b_text, "ours_text": None,
                     "theirs_text": _block_text(t)}
                )
                decisions[block_id] = t
        elif o is not None and t is None:
            if _block_sig(o) == b_sig:
                decisions[block_id] = None
            else:
                conflicts.append(
                    {"block_id": block_id, "type": "delete_modify",
                     "base_text": b_text, "ours_text": _block_text(o),
                     "theirs_text": None}
                )
                decisions[block_id] = o
        else:
            decisions[block_id] = None

    def _base_order(side: list[dict]) -> list[str]:
        side_ids = [b["id"] for b in side]
        present = {b["id"] for b in side}
        return [bid for bid in side_ids if bid in base_map and bid in present]

    base_ours_order = _base_order(ours)
    base_theirs_order = _base_order(theirs)
    base_present_ours = [bid for bid in base_ids if bid in ours_map]
    base_present_theirs = [bid for bid in base_ids if bid in theirs_map]
    ours_moved = base_ours_order != base_present_ours
    theirs_moved = base_theirs_order != base_present_theirs
    chosen_order = list(base_ids)
    if ours_moved and not theirs_moved:
        chosen_order = base_ours_order + [i for i in base_ids if i not in ours_map]
    elif theirs_moved and not ours_moved:
        chosen_order = base_theirs_order + [i for i in base_ids if i not in theirs_map]
    elif ours_moved and theirs_moved and base_ours_order != base_theirs_order:
        conflicts.append(
            {"block_id": "__order__", "type": "order", "base_text": "",
             "ours_text": ",".join(base_ours_order),
             "theirs_text": ",".join(base_theirs_order)}
        )
        order_resolution = resolutions.get("__order__") or {}
        if order_resolution.get("choice") == "theirs":
            chosen_order = base_theirs_order + [i for i in base_ids if i not in theirs_map]
        else:
            chosen_order = base_ours_order + [i for i in base_ids if i not in ours_map]

    result: list[dict] = []
    result_ids: list[str] = []
    for block_id in chosen_order:
        chosen = decisions.get(block_id)
        if chosen is not None:
            result.append(chosen)
            result_ids.append(block_id)

    added_handled: set[str] = set()
    for side_map, side_list in ((ours_map, ours), (theirs_map, theirs)):
        last_after: dict[str | None, str] = {}
        for index, block in enumerate(side_list):
            block_id = block["id"]
            if block_id in base_map or block_id in added_handled:
                continue
            added_handled.add(block_id)
            chosen = block
            other = (theirs_map if side_map is ours_map else ours_map).get(block_id)
            if other is not None and _block_sig(other) != _block_sig(block):
                conflicts.append(
                    {"block_id": block_id, "type": "text", "base_text": "",
                     "ours_text": _block_text(block if side_map is ours_map else other),
                     "theirs_text": _block_text(other if side_map is ours_map else block)}
                )
            predecessor: str | None = None
            for prev_id in reversed([b["id"] for b in side_list[:index]]):
                if prev_id in result_ids:
                    predecessor = prev_id
                    break
            anchor = last_after.get(predecessor, predecessor)
            if anchor is None or anchor not in result_ids:
                position = 0
            else:
                position = result_ids.index(anchor) + 1
            result.insert(position, chosen)
            result_ids.insert(position, block_id)
            last_after[predecessor] = block_id

    unresolved: list[dict] = []
    result_map = {b["id"]: b for b in result}
    for conflict in conflicts:
        block_id = conflict["block_id"]
        resolution = resolutions.get(block_id) or {}
        if not resolution or not resolution.get("choice"):
            unresolved.append(conflict)
            continue
        if conflict["type"] == "order":
            continue
        choice = resolution["choice"]
        if conflict["type"] == "delete_modify":
            if choice == "ours":
                wanted = conflict["ours_text"]
            elif choice == "theirs":
                wanted = conflict["theirs_text"]
            else:
                wanted = resolution.get("custom_text")
        else:
            if choice == "ours":
                wanted = conflict["ours_text"]
            elif choice == "theirs":
                wanted = conflict["theirs_text"]
            else:
                wanted = resolution.get("custom_text")
        template = (
            result_map.get(block_id) or ours_map.get(block_id)
            or theirs_map.get(block_id) or base_map.get(block_id)
            or {"id": block_id, "type": "paragraph"}
        )
        if wanted is None:
            if block_id in result_map:
                result = [b for b in result if b["id"] != block_id]
                result_ids = [i for i in result_ids if i != block_id]
                result_map.pop(block_id, None)
        else:
            new_block = _plain_block(template, wanted)
            if block_id in result_map:
                position = result_ids.index(block_id)
                result[position] = new_block
            else:
                result.append(new_block)
                result_ids.append(block_id)
            result_map[block_id] = new_block
    return {"blocks": result, "conflicts": unresolved}
