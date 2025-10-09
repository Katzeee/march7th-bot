from pydantic import BaseModel
from nonebot import get_plugin_config, logger


class Config(BaseModel):
    rr_support_groups: list[str] = []
    rr_user_blacklist: list[str] = []


CONFIG: Config = get_plugin_config(Config)

logger.info(f"Config is {CONFIG}")
