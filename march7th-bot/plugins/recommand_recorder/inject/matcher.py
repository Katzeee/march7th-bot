# Inject behavior: make nonebot_plugin_parser matchers._message_reaction a no-op
try:
    import types
    import nonebot_plugin_parser.matchers as _nbp_matchers

    async def _noop_message_reaction(event, status):
        return None

    if not isinstance(getattr(_nbp_matchers, "_message_reaction", None), types.FunctionType):
        # If it's missing or not a function, just set it
        _nbp_matchers._message_reaction = _noop_message_reaction  # type: ignore[attr-defined]
    else:
        # Replace existing implementation
        _nbp_matchers._message_reaction = _noop_message_reaction  # type: ignore[attr-defined]
except Exception:
    # Silently ignore if the library is unavailable at import time
    pass

