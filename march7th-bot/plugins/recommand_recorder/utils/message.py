from nonebot_plugin_alconna import CustomNode, UniMessage


class MessageUtils:
    @staticmethod
    def build_forward_message(self_id: str, texts: list[str]) -> UniMessage:
        return UniMessage.reference(*[CustomNode(uid=self_id, name="", content=UniMessage.text(text)) for text in texts])
