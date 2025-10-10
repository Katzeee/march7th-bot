import re
from datetime import datetime
from enum import Enum
from pathlib import Path

from nonebot.adapters import Event
from nonebot.internal.matcher import current_bot
from nonebot_plugin_alconna.uniseg import get_message_id
from nonebot_plugin_parser.matchers import (
    KeyPatternMatched,
    Keyword,
    _get_enabled_patterns,
    on_keyword_regex,
    KEYWORD_PARSER_MAP,
    RESULT_CACHE,
)

from ..data import CONFIG, DATA_DIR, MESSAGE_LINK_INDEX, NEXT_RECORD_ID, SENT_LINK_UID, RecordSchema, RecordTable
from .utils import get_group_id


parser_matcher = on_keyword_regex(*_get_enabled_patterns(), priority=2)
parser_matcher.block = False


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
            if uid and uid != bot_self_id and uid not in CONFIG.rr_user_blacklist:
                members.append(uid)
    except Exception:
        members = []
    return members


@parser_matcher.handle()
async def parser_matcher_func(
    event: Event,
    keyword: str = Keyword(),
    matched: re.Match[str] = KeyPatternMatched(),
):
    group_id = get_group_id(event)
    if not group_id or group_id not in CONFIG.rr_support_groups:
        return

    bot = current_bot.get()
    platform = keyword  # default to keyword; will be replaced if parse succeeds

    # Pre-parse and write to shared RESULT_CACHE so downstream parser reads from cache
    cache_key = matched.group(0)
    parse_result = None
    try:
        parser = KEYWORD_PARSER_MAP.get(keyword)
        if parser is not None:
            parse_result = await parser.parse(matched)
            RESULT_CACHE[cache_key] = parse_result
            # Prefer platform name from result
            if getattr(parse_result, "platform", None) and getattr(parse_result.platform, "name", None):
                platform = parse_result.platform.name
    except Exception:
        parse_result = None

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # Fill author and publish_datetime from ParseResult when available
    author = ""
    publish_dt = ""
    title = ""
    link = ""
    if parse_result is not None:
        try:
            author = parse_result.author.name if parse_result.author else ""
        except Exception:
            author = ""
        try:
            if parse_result.timestamp is not None:
                publish_dt = datetime.fromtimestamp(parse_result.timestamp).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            publish_dt = ""
        try:
            title = parse_result.title if parse_result.title else ""
        except Exception:
            title = ""
        try:
            link = parse_result.url if parse_result.url else matched.group(0)
        except Exception:
            link = matched.group(0)

    # Deduplicate by SENT_LINKS
    sent_link_uid = SENT_LINK_UID.setdefault(group_id, set())
    link_uid = f"{author}|{publish_dt}"
    if link_uid in sent_link_uid:
        # todo: notify duplicate
        return

    csv_dir: Path = Path(DATA_DIR)
    csv_dir.mkdir(parents=True, exist_ok=True)
    csv_path: Path = csv_dir / f"{group_id}.csv"

    members = await _fetch_group_members_excluding_blacklist(bot, group_id, bot.self_id)
    table = RecordTable(csv_path)
    # Ensure header/members once per event handling
    table.ensure_header_and_members(members)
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

    # Append record via RecordTable
    record_values = {
        RecordSchema.Header.ID: record_id,
        RecordSchema.Header.MESSAGE_IDS: repr([msg_id]),
        RecordSchema.Header.LINK: link,
        RecordSchema.Header.TITLE: title,
        RecordSchema.Header.AUTHOR: author,
        RecordSchema.Header.PUBLISH_DATETIME: publish_dt,
        RecordSchema.Header.DATETIME: now_str,
        RecordSchema.Header.PLATFORM: platform,
    }
    if sender_id in members:
        record_values[sender_id] = str(int(WatchStatus.WATCHED))
    table.append_record(members, record_values)

    # Update in-memory indexes and next id
    if msg_id:
        msg_map = MESSAGE_LINK_INDEX.setdefault(group_id, {})

        msg_map[msg_id] = record_id
    NEXT_RECORD_ID[group_id] = next_id + 1

    # Update SENT_LINKS after successful append
    sent_link_uid.add(link_uid)

    # Send confirmation message
    # await MessageUtils.build_forward_message(bot.self_id, ["🎉", link_text]).send()
