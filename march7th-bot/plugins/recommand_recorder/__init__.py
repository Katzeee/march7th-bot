from nonebot import require
from nonebot.plugin import PluginMetadata

require("nonebot_plugin_parser")
require("nonebot_plugin_localstore")
require("nonebot_plugin_apscheduler")

from . import data
from . import matcher
from . import schedule
from .data import Config

__plugin_meta__ = PluginMetadata(
    name="recommand_recorder",
    description="",
    usage="",
    config=Config,
)

