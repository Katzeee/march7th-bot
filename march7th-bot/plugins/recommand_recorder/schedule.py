from pathlib import Path

from nonebot import get_bots, logger
from nonebot_plugin_alconna import Target, UniMessage
from nonebot_plugin_apscheduler import scheduler

from .data import CONFIG, DATA_DIR, RecordSchema, RecordTable


def _get_unwatched_rows(csv_path: Path) -> list[list[str]]:
    try:
        table = RecordTable(csv_path)
        df = table.get_unwatched_df()
        if df.empty:
            return []
        header = list(df.columns)
        rows = [header] + df.astype(str).values.tolist()
        return rows[1:]
    except Exception as e:
        logger.warning(f"Failed reading {csv_path}: {e}")
        return []


def _build_forward_nodes(bot_id: str, link_rows: list[list[str]]) -> list[str]:
    try:
        if not link_rows:
            return []
        header = RecordSchema.FIXED_COLUMNS
        max_len = max(len(r) for r in link_rows)
        if max_len > len(header):
            header = header + [f"member_{i}" for i in range(max_len - len(header))]
        import pandas as pd

        df = pd.DataFrame(link_rows, columns=header).fillna("")
        table = RecordTable(Path("/dev/null"))
        return table.build_forward_texts(df)
    except Exception:
        texts = []
        for row in link_rows:
            try:
                link = row[RecordSchema.index_of(RecordSchema.FIXED_COLUMNS, RecordSchema.Header.LINK) or 2]
                platform_idx = RecordSchema.index_of(RecordSchema.FIXED_COLUMNS, RecordSchema.Header.PLATFORM)
                platform = row[platform_idx] if platform_idx is not None and len(row) > platform_idx else ""
                texts.append(f"[{platform}] {link}")
            except Exception:
                continue
        return texts


@scheduler.scheduled_job("cron", second="0")
async def send_unwatched_links():
    print("here cron")
    # Iterate supported groups
    for group_id in CONFIG.rr_support_groups:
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
        for self_id, bot in get_bots().items():
            try:
                await UniMessage.text("123").send(Target(group_id=group_id, self_id=self_id, private=False))
                # for t in texts:
                #     await bot.call_api("send_group_msg", group_id=int(group_id), message=t)
                # break
            except Exception:
                continue
