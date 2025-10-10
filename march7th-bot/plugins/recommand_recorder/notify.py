from pathlib import Path

from nonebot import get_bots, logger, on_message
from nonebot.adapters.onebot.v11 import GroupMessageEvent
from nonebot.rule import fullmatch
from nonebot_plugin_alconna import At, Segment, Target, Text, UniMessage
from nonebot_plugin_apscheduler import scheduler

from .data import CONFIG, DATA_DIR, RecordSchema, RecordTable
from .utils import MessageUtils


def _build_unwatched_texts_by_user(csv_path: Path) -> list[UniMessage]:
    try:
        table = RecordTable(csv_path)
        per_user_records = table.get_unwatched_by_user_records()
        formatted: list[UniMessage] = []
        for uid, records in per_user_records.items():
            texts: list[Segment] = []
            texts.extend([Text("以下是用户 "), At("user", uid), Text(f" 尚未观看的链接，共 {len(records)} 条：\n")])
            for i, rec in enumerate(records):
                parts = []
                platform = rec.get(RecordSchema.Header.PLATFORM, "")
                link = rec.get(RecordSchema.Header.LINK, "")
                rid = rec.get(RecordSchema.Header.ID, "")
                title = rec.get(RecordSchema.Header.TITLE, "")
                author = rec.get(RecordSchema.Header.AUTHOR, "")
                pub_dt = rec.get(RecordSchema.Header.PUBLISH_DATETIME, "")
                sent_dt = rec.get(RecordSchema.Header.DATETIME, "")
                parts.append(f"{i + 1}. ")
                parts.append(f"{title} [{platform}] {link}")
                meta = []
                if rid:
                    meta.append(f"id={rid}")
                if author:
                    meta.append(f"author={author}")
                if pub_dt:
                    meta.append(f"published={pub_dt}")
                if sent_dt:
                    meta.append(f"sent={sent_dt}")
                if meta:
                    parts.append(" (" + ", ".join(meta) + ")")
                texts.extend([Text("".join(parts)), Text("\n")])
            if texts:
                formatted.append(UniMessage(texts))
        return formatted
    except Exception as e:
        logger.warning(f"Failed reading {csv_path}: {e}")
        return []


@scheduler.scheduled_job("cron", hour="22")
async def cron_send_unwatched_links():
    await send_unwatched_links()


@on_message(rule=fullmatch("什么还没看")).handle()
async def send_unwatched_links_func(event: GroupMessageEvent):
    await send_unwatched_links(event.group_id)


async def send_unwatched_links(group_id: int | None = None):
    # Iterate supported groups
    for gid in CONFIG.rr_support_groups:
        if group_id and gid != group_id:
            continue
        csv_path = Path(DATA_DIR) / f"{gid}.csv"
        if not csv_path.exists():
            logger.info(f"{csv_path} not exsits")
            continue
        per_user_texts = _build_unwatched_texts_by_user(csv_path)
        if not per_user_texts:
            logger.info(f"{csv_path} all watched")
            continue
        # Build messages per user
        for self_id, bot in get_bots().items():
            try:
                # todo: check bot in group
                target = Target(id=gid, self_id=self_id, private=False)
                await MessageUtils.build_forward_message(self_id, per_user_texts).send(target)
            except Exception as e:
                logger.info(f"Bot {self_id} cannot send to group {gid}, try next, error: {e}")
                continue
