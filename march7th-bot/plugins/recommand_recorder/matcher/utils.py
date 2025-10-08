from typing import Optional
from nonebot.adapters.onebot.v11.event import GroupMessageEvent
from nonebot.adapters import Event
from nonebot_plugin_alconna.uniseg import get_target


def get_group_id(event: Event) -> Optional[str]:
    """Extract group id from event if present.

    Prefer OneBot v11 GroupMessageEvent; otherwise try uniseg target fallback.
    """
    if isinstance(event, GroupMessageEvent):
        return str(event.group_id)
    try:
        target = get_target(event)
        if isinstance(target, tuple) and len(target) >= 2:
            return str(target[1])
        if isinstance(target, dict) and "group_id" in target:
            return str(target.get("group_id"))
    except Exception:
        pass
    return None
