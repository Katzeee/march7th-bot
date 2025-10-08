from pathlib import Path
import csv
from datetime import datetime, timedelta, timezone

from nonebot import require, get_bots, logger

from .config import DATA_DIR, CONFIG

require("nonebot_plugin_apscheduler")
from nonebot_plugin_apscheduler import scheduler


def _get_unwatched_rows(csv_path: Path) -> list[list[str]]:
    try:
        with csv_path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)
        if not rows:
            return []
        header = rows[0]
        # member columns start after fixed 7 columns
        member_start = 7
        unwatched = []
        for row in rows[1:]:
            cells = row[member_start:]
            # consider unwatched if all member cells are empty
            if any(c.strip() == "" for c in cells):
                unwatched.append(row)
        return unwatched
    except Exception as e:
        logger.warning(f"Failed reading {csv_path}: {e}")
        return []


def _build_forward_nodes(bot_id: str, link_rows: list[list[str]]) -> list[str]:
    # For simplicity, just extract link text to send
    # Schema: [id, message_ids, link, author, publish_datetime, datetime, platform, ...]
    texts = []
    for row in link_rows:
        try:
            link = row[2]
            platform = row[6] if len(row) > 6 else ""
            texts.append(f"[{platform}] {link}")
        except Exception:
            continue
    return texts


@scheduler.scheduled_job("cron", hour=1, minute=21)
async def send_unwatched_links_hourly():
    logger.info("here cron")
    # Iterate supported groups
    for group_id in CONFIG.support_groups:
        csv_path = Path(DATA_DIR) / f"{group_id}.csv"
        if not csv_path.exists():
            logger.info(f"{csv_path} not exsits")
            continue
        rows = _get_unwatched_rows(csv_path)
        if not rows:
            logger.info(f"{csv_path} all watched")
            continue
        texts = _build_forward_nodes("", rows)
        if not texts:
            logger.info(f"{csv_path} no texts built")
            continue
        # Send via any available bot that can send to the group
        for _, bot in get_bots().items():
            try:
                for t in texts:
                    await bot.call_api("send_group_msg", group_id=int(group_id), message=t)
                break
            except Exception:
                continue
