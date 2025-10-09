from pathlib import Path

from nonebot import logger, on_message
from nonebot.adapters.onebot.v11 import MessageEvent
from nonebot.adapters.onebot.v11.event import Reply
from nonebot.params import EventPlainText
from nonebot.rule import Rule

from ..data import CONFIG, DATA_DIR, MESSAGE_LINK_INDEX, RecordTable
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
    if not group_id or group_id not in CONFIG.rr_support_groups:
        return
    reply: Reply | None = getattr(event, "reply", None)
    if not reply:
        return
    logger.debug(f"Received reply in group {group_id}: {message}, reply to {reply.message_id}")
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

    table = RecordTable(csv_path)
    _ = table.update_user_cell(record_id, user_id, value)
