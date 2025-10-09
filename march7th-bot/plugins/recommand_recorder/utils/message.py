from nonebot_plugin_alconna import CustomNode, UniMessage


class MessageUtils:
    @staticmethod
    def build_forward_message(
        self_id: str, contents: list[str] | list[UniMessage] | list[str | UniMessage]
    ) -> UniMessage:
        nodes = []
        for text in contents:
            if isinstance(text, str):
                nodes.append(CustomNode(uid=self_id, name="", content=UniMessage.text(text)))
            elif isinstance(text, UniMessage):
                nodes.append(CustomNode(uid=self_id, name="", content=text))
        return UniMessage.reference(*nodes)
