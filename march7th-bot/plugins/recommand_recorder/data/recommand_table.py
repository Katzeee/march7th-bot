from pathlib import Path
from typing import Dict, List, Optional
import pandas as pd


class RecordSchema:
    class Header:
        ID = "id"
        MESSAGE_IDS = "message_ids"
        LINK = "link"
        AUTHOR = "author"
        PUBLISH_DATETIME = "publish_datetime"
        DATETIME = "datetime"
        PLATFORM = "platform"

    FIXED_COLUMNS: List[str] = [
        Header.ID,
        Header.MESSAGE_IDS,
        Header.LINK,
        Header.AUTHOR,
        Header.PUBLISH_DATETIME,
        Header.DATETIME,
        Header.PLATFORM,
    ]

    MEMBER_START_INDEX: int = len(FIXED_COLUMNS)

    @staticmethod
    def build_header(members: List[str]) -> List[str]:
        return [*RecordSchema.FIXED_COLUMNS, *members]

    @staticmethod
    def index_of(header: List[str], name: str) -> Optional[int]:
        try:
            return header.index(name)
        except ValueError:
            return None


class RecordTable:
    """Encapsulates CSV storage backed by pandas DataFrame.

    Guarantees header layout and provides convenience operations.
    """

    def __init__(self, csv_path: Path) -> None:
        self.csv_path = csv_path

    def _read_dataframe(self) -> pd.DataFrame:
        if not self.csv_path.exists():
            return pd.DataFrame()
        try:
            return pd.read_csv(self.csv_path, dtype=str, keep_default_na=False)
        except Exception:
            return pd.DataFrame()

    def _write_dataframe(self, df: pd.DataFrame) -> None:
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(self.csv_path, index=False, encoding="utf-8")

    def ensure_header_and_members(self, members: List[str]) -> None:
        """Ensure file exists with correct fixed header, and ensure all member columns exist.

        Adds new member columns if missing. Does not remove old member columns.
        """
        df = self._read_dataframe()
        if df.empty:
            header = RecordSchema.build_header(members)
            df = pd.DataFrame(columns=header)
            self._write_dataframe(df)
            return
        # Ensure fixed columns exist in correct order at minimum
        for name in RecordSchema.FIXED_COLUMNS:
            if name not in df.columns:
                df.insert(len([c for c in df.columns if c in RecordSchema.FIXED_COLUMNS]), name, "")
        # Ensure member columns
        for uid in members:
            if uid not in df.columns:
                df[uid] = ""
        self._write_dataframe(df)

    def append_record(self, members: List[str], record_values: Dict[str, str]) -> None:
        df = self._read_dataframe()
        if df.empty:
            df = pd.DataFrame(columns=RecordSchema.build_header(members))
        # Ensure member columns present
        for uid in members:
            if uid not in df.columns:
                df[uid] = ""
        row_data: Dict[str, str] = {}
        for name in RecordSchema.FIXED_COLUMNS:
            row_data[name] = record_values.get(name, "")
        for uid in members:
            row_data[uid] = record_values.get(uid, "")
        df = pd.concat([df, pd.DataFrame([row_data])], ignore_index=True)
        self._write_dataframe(df)

    def update_user_cell(self, record_id: str, user_id: str, value: str) -> bool:
        df = self._read_dataframe()
        if df.empty:
            return False
        if user_id not in df.columns:
            df[user_id] = ""
        if RecordSchema.Header.ID not in df.columns:
            return False
        mask = df[RecordSchema.Header.ID].astype(str) == str(record_id)
        if not mask.any():
            return False
        df.loc[mask, user_id] = value
        self._write_dataframe(df)
        return True

    def get_unwatched_df(self) -> pd.DataFrame:
        df = self._read_dataframe()
        if df.empty:
            return df
        member_cols = [c for c in df.columns if c not in RecordSchema.FIXED_COLUMNS]
        if not member_cols:
            return df
        mask_unwatched = df[member_cols].apply(lambda r: any(str(x).strip() == "" for x in r), axis=1)
        return df.loc[mask_unwatched]

    def build_forward_texts(self, df: Optional[pd.DataFrame] = None) -> List[str]:
        if df is None:
            df = self._read_dataframe()
        if df.empty:
            return []
        link_col = RecordSchema.Header.LINK
        platform_col = RecordSchema.Header.PLATFORM
        links = df.get(link_col, pd.Series(dtype=str)).astype(str)
        platforms = df.get(platform_col, pd.Series([""] * len(df))).astype(str)
        return [f"[{p}] {l}" for p, l in zip(platforms, links)]
