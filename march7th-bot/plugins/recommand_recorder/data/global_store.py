from pathlib import Path

import nonebot_plugin_localstore as store
import pandas as pd
from nonebot import logger

from .recommand_table import RecordSchema  # centralized CSV schema

DATA_DIR = store.get_plugin_data_dir()

logger.info(f"Data dir at {DATA_DIR}")

# A mapping of group_id -> set of links that have been recorded already.
# links are changeable, so we store author+publish_dt
SENT_LINK_UID: dict[str, set[str]] = {}
# Mapping: group_id -> (message_id -> record_id)
MESSAGE_LINK_INDEX: dict[str, dict[str, str]] = {}
# Next incremental record id per group
NEXT_RECORD_ID: dict[str, int] = {}


def _load_existing_links_from_csvs(data_dir: Path) -> None:
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        for csv_file in data_dir.glob("*.csv"):
            group_id = csv_file.stem
            link_uids: set[str] = set()
            msg_to_id: dict[str, str] = {}
            max_id = 0
            try:
                df = pd.read_csv(csv_file, dtype=str, keep_default_na=False)
                for _, row in df.iterrows():
                    rec_id = str(row.get(RecordSchema.Header.ID, "")).strip()
                    if rec_id.isdigit():
                        max_id = max(max_id, int(rec_id))
                    author = str(row.get(RecordSchema.Header.AUTHOR, "")).strip()
                    publish_dt = str(row.get(RecordSchema.Header.PUBLISH_DATETIME, "")).strip()
                    link_uid = f"{author}|{publish_dt}"
                    if link_uid != "|":
                        link_uids.add(link_uid)
                    raw_msg_ids = eval(str(row.get(RecordSchema.Header.MESSAGE_IDS, "[]")))
                    if raw_msg_ids and rec_id:
                        for mid in raw_msg_ids:
                            mid = str(mid)
                            if mid.strip(r"\'\" "):
                                msg_to_id[mid] = rec_id
            except Exception as e:
                logger.warning(f"Failed to load CSV {csv_file}: {e}")
            if link_uids:
                SENT_LINK_UID[group_id] = link_uids
            if msg_to_id:
                MESSAGE_LINK_INDEX[group_id] = msg_to_id
            NEXT_RECORD_ID[group_id] = max_id + 1
    except Exception as e:
        logger.warning(f"Failed to scan data dir for CSVs: {e}")


# Initialize SENT_LINKS at import time
_load_existing_links_from_csvs(DATA_DIR)

logger.debug(f"SENT_LINK_UID: {SENT_LINK_UID}")
logger.debug(f"MESSAGE_LINK_INDEX: {MESSAGE_LINK_INDEX}")
