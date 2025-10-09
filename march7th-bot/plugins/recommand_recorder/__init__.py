from nonebot import require
from nonebot.plugin import PluginMetadata

require("nonebot_plugin_parser")
require("nonebot_plugin_localstore")
require("nonebot_plugin_apscheduler")

from . import data  # noqa: E402, F401
from . import matcher  # noqa: E402, F401
from . import schedule  # noqa: E402, F401
from . import inject  # noqa: E402, F401
from .data import Config  # noqa: E402

__plugin_meta__ = PluginMetadata(
    name="recommand_recorder",
    description="",
    usage="",
    config=Config,
)
