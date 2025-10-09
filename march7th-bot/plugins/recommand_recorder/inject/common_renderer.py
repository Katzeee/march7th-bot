# Inject behavior: disable video play button drawing in nonebot_plugin_parser CommonRenderer
try:
    from nonebot_plugin_parser.renders.common import CommonRenderer as _NBP_CommonRenderer

    def _noop_video_button(self, image, x_pos, y_pos, width, height):
        # Intentionally do nothing to suppress drawing the video play overlay
        return None

    # Apply monkey patch once
    if getattr(_NBP_CommonRenderer._draw_video_play_button, "__name__", "") != "_noop_video_button":
        _NBP_CommonRenderer._draw_video_play_button = _noop_video_button  # type: ignore[attr-defined]
except Exception:
    # If the renderer cannot be imported, skip patching silently
    pass
