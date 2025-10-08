import csv
from pathlib import Path
from typing import Optional

from nonebot.adapters.onebot.v11 import MessageEvent
from nonebot.adapters.onebot.v11.event import GroupMessageEvent, Reply
from nonebot import on_message, logger
from nonebot.params import EventPlainText
from nonebot.rule import Rule

from ..config import DATA_DIR, MESSAGE_LINK_INDEX, CONFIG
from .utils import get_group_id


def _parse_status_or_rating(text: str) -> str:
    t = text.strip()
    # direct enum values
    if t in {"200", "300"}:
        return t
    # rating 1-10
    if t.isdigit():
        n = int(t)
        if 1 <= n <= 10:
            return str(n)
    # default watched
    return "200"


def _update_record_cell(csv_path: Path, record_id: str, user_id: str, value: str) -> bool:
    # Read all, update, write back (small scale acceptable)
    rows = []
    updated = False
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        rows = list(reader)
    if not rows:
        return False
    header = rows[0]
    id_idx = header.index("id")
    user_col = header.index(user_id)
    for i in range(1, len(rows)):
        row = rows[i]
        if id_idx < len(row) and row[id_idx] == record_id:
            # pad row if necessary
            if len(row) <= user_col:
                row += [""] * (user_col - len(row) + 1)
            row[user_col] = value
            rows[i] = row
            updated = True
            break
    if updated:
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(rows)
    return updated

def is_reply() -> Rule:
    async def reply_checker(event: MessageEvent) -> bool:
        reply: Reply | None = getattr(event, "reply", None)
        if reply:
            return True
        return False
    return Rule(reply_checker)

response_matcher = on_message(rule=is_reply(), priority=1)

@response_matcher.handle()
async def _(event: MessageEvent, message: str = EventPlainText()):
    # Only process replies in supported groups
    group_id = get_group_id(event)
    if not group_id or group_id not in CONFIG.support_groups:
        return
    reply: Reply | None = getattr(event, "reply", None)
    if not reply:
        return
    replied_mid = str(reply.message_id)
    rec_map = MESSAGE_LINK_INDEX.get(group_id) or {}
    record_id = rec_map.get(replied_mid)
    if not record_id:
        logger.info(f"{record_id} not found in group {group_id}")
        return

    # Determine value
    value = _parse_status_or_rating(message)
    csv_path = Path(DATA_DIR) / f"{group_id}.csv"
    user_id = str(getattr(event, "user_id", ""))
    res = _update_record_cell(csv_path, record_id, user_id, value)
    # logger.info(f"Try write record {record_id}: user {user_id}, value {value}, res {res}")
