from pydantic import BaseModel
from nonebot import get_plugin_config, require, logger
from pathlib import Path
import csv
from typing import Dict, Set

require("nonebot_plugin_localstore")

import nonebot_plugin_localstore as store
DATA_DIR = store.get_plugin_data_dir()

logger.info(f"Data dir at {DATA_DIR}")


class Config(BaseModel):
    support_groups: list[str] = []
    user_blacklist: list[str] = []

CONFIG: Config = get_plugin_config(Config)

logger.info(f"Config is {CONFIG}")

# A mapping of group_id -> set of links that have been recorded already.
SENT_LINKS: Dict[str, Set[str]] = {}
# Mapping: group_id -> (message_id -> record_id)
MESSAGE_LINK_INDEX: Dict[str, Dict[str, str]] = {}
# Next incremental record id per group
NEXT_RECORD_ID: Dict[str, int] = {}

def _load_existing_links_from_csvs(data_dir: Path) -> None:
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        for csv_file in data_dir.glob("*.csv"):
            group_id = csv_file.stem
            links: Set[str] = set()
            msg_to_id: Dict[str, str] = {}
            max_id = 0
            try:
                with csv_file.open("r", encoding="utf-8", newline="") as f:
                    reader = csv.reader(f)
                    header = next(reader, None) or []
                    # Resolve indices by header names for robustness
                    def idx(name: str) -> int | None:
                        try:
                            return header.index(name)
                        except ValueError:
                            return None

                    id_idx = idx("id")
                    msg_ids_idx = idx("message_ids")
                    link_idx = idx("link")

                    for row in reader:
                        if not row:
                            continue
                        rec_id = row[id_idx].strip() if id_idx is not None and id_idx < len(row) else ""
                        if rec_id.isdigit():
                            max_id = max(max_id, int(rec_id))
                        link = row[link_idx].strip() if link_idx is not None and link_idx < len(row) else ""
                        if link:
                            links.add(link)
                        raw_msg_ids = row[msg_ids_idx].strip() if msg_ids_idx is not None and msg_ids_idx < len(row) else ""
                        if raw_msg_ids and rec_id:
                            for mid in raw_msg_ids.split(","):
                                mid = mid.strip()
                                if mid:
                                    msg_to_id[mid] = rec_id
            except Exception as e:
                logger.warning(f"Failed to load CSV {csv_file}: {e}")
            if links:
                SENT_LINKS[group_id] = links
            if msg_to_id:
                MESSAGE_LINK_INDEX[group_id] = msg_to_id
            NEXT_RECORD_ID[group_id] = max_id + 1
    except Exception as e:
        logger.warning(f"Failed to scan data dir for CSVs: {e}")

# Initialize SENT_LINKS at import time
_load_existing_links_from_csvs(DATA_DIR)

# logger.info(MESSAGE_LINK_INDEX)