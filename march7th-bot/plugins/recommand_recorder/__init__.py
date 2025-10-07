import re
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



from nonebot.adapters import Event
from nonebot.adapters.onebot.v11 import Message
from nonebot_plugin_parser.matchers import _get_enabled_patterns, on_keyword_regex, Keyword, KeyPatternMatched
from nonebot_plugin_alconna.uniseg import get_message_id, get_target, message_reaction, get_bot 
from nonebot_plugin_alconna import CustomNode, UniMessage
from nonebot.internal.matcher import current_bot, current_event

parser_matcher = on_keyword_regex(*_get_enabled_patterns(), priority=2)
# parser_matcher.block = False

@parser_matcher.handle()
async def _(
    event: Event,
    keyword: str = Keyword(),
    matched: re.Match[str] = KeyPatternMatched(),
):
    # message_id = get_message_id(event)
    bot = current_bot.get()
    print(keyword)
    print(matched.group(0))

    aggregated_message = [
        CustomNode(uid=bot.self_id, name="?", content=UniMessage.text("🎉")),
        CustomNode(uid=bot.self_id, name="?", content=UniMessage.text(matched.group(0))),
    ]

    await UniMessage.reference(*aggregated_message).send()