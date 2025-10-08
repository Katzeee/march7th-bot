from nonebot import get_plugin_config, require
from nonebot.plugin import PluginMetadata


from .config import Config

__plugin_meta__ = PluginMetadata(
    name="recommand_recorder",
    description="",
    usage="",
    config=Config,
)

config = get_plugin_config(Config)

require("nonebot_plugin_parser")


from . import matcher
from .import schedule