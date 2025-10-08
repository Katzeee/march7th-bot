import re
import csv
from datetime import datetime
from pathlib import Path
from enum import Enum

from nonebot.adapters import Event
from nonebot.adapters.onebot.v11 import Message
from nonebot.adapters.onebot.v11.event import GroupMessageEvent
from nonebot_plugin_parser.matchers import _get_enabled_patterns, on_keyword_regex, Keyword, KeyPatternMatched
from nonebot_plugin_alconna import CustomNode, UniMessage
from nonebot.internal.matcher import current_bot
from nonebot_plugin_alconna.uniseg import get_message_id, get_target, message_reaction, get_bot 
from ..config import CONFIG, DATA_DIR, SENT_LINKS, MESSAGE_LINK_INDEX, NEXT_RECORD_ID
from .utils import get_group_id


parser_matcher = on_keyword_regex(*_get_enabled_patterns(), priority=2)
# parser_matcher.block = False

class WatchStatus(int, Enum):
    WATCHED = 200
    NOT_INTERESTED = 300
    # 1-10 reserved for rating

async def _fetch_group_members_excluding_blacklist(bot, group_id: str, bot_self_id: str) -> list[str]:
    members: list[str] = []
    try:
        member_list = await bot.call_api("get_group_member_list", group_id=int(group_id))
        for m in member_list:
            uid = str(m.get("user_id"))
            if uid and uid != bot_self_id and uid not in CONFIG.user_blacklist:
                members.append(uid)
    except Exception:
        members = []
    return members

def _ensure_csv_with_header(csv_path: Path, members: list[str]) -> None:
    if not csv_path.exists():
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            # Columns: id, message_ids(list joined by comma), link, author, publish_datetime, datetime (sent time), platform, then member columns
            header_row = ["id", "message_ids", "link", "author", "publish_datetime", "datetime", "platform", *members]
            writer.writerow(header_row)

@parser_matcher.handle()
async def _(
    event: Event,
    keyword: str = Keyword(),
    matched: re.Match[str] = KeyPatternMatched(),
):
    group_id = get_group_id(event)
    if not group_id or group_id not in CONFIG.support_groups:
        return

    bot = current_bot.get()
    link_text = matched.group(0)
    platform = keyword  # use keyword as platform

    # Deduplicate by SENT_LINKS
    sent_set = SENT_LINKS.setdefault(group_id, set())
    if link_text in sent_set:
        return

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # author and publish_datetime are unknown for now
    author_text = ""
    publish_dt = ""

    csv_dir: Path = Path(DATA_DIR)
    csv_dir.mkdir(parents=True, exist_ok=True)
    csv_path: Path = csv_dir / f"{group_id}.csv"

    members = await _fetch_group_members_excluding_blacklist(bot, group_id, bot.self_id)
    _ensure_csv_with_header(csv_path, members)
    sender_id = str(getattr(event, "user_id", ""))

    # Build record id and message ids
    # Incremental per-group id
    next_id = NEXT_RECORD_ID.get(group_id, 1)
    record_id = str(next_id)
    msg_id = ""
    try:
        msg_id = str(get_message_id(event))
    except Exception:
        msg_id = ""

    # Write row including id and message_ids
    with csv_path.open("a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        row_prefix = [record_id, ",".join([m for m in [msg_id] if m]), link_text, author_text, publish_dt, now_str, platform]
        statuses = [""] * len(members)
        try:
            idx = members.index(sender_id)
            statuses[idx] = str(int(WatchStatus.WATCHED))
        except ValueError:
            pass
        writer.writerow(row_prefix + statuses)

    # Update in-memory indexes and next id
    if msg_id:
        msg_map = MESSAGE_LINK_INDEX.setdefault(group_id, {})
        msg_map[msg_id] = record_id
    NEXT_RECORD_ID[group_id] = next_id + 1

    # Update SENT_LINKS after successful append
    sent_set.add(link_text)

    aggregated_message = [
        CustomNode(uid=bot.self_id, name="", content=UniMessage.text("🎉")),
        CustomNode(uid=bot.self_id, name="", content=UniMessage.text(link_text)),
    ]

    await UniMessage.reference(*aggregated_message).send()