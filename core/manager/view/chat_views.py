from . import langconsts as lc

from core.hcore.chatviewbase import ChatViewBase
from core.hcore.types import Message


class ClearView(ChatViewBase):
    title = lc.PURE_TEXT

    @classmethod
    def message_to_text(cls, message: Message) -> str:
        text = ""
        for fragment in message.fragments:
            if fragment.type != Message.Fragment.Type.BODY:
                continue
            if fragment.text:
                text += fragment.text

        return text

    @classmethod
    def chat_to_text(cls, chat: list[Message]) -> str:
        lines = []
        for msg in chat:
            lines.append(cls.message_to_text(msg))
            lines.append("")

        return "\n".join(lines)

class SimpleView(ChatViewBase):
    title = lc.STANDARD

    @classmethod
    def message_to_text(cls, message: Message) -> str:
        text = ""
        for fragment in message.fragments:
            if fragment.type != Message.Fragment.Type.BODY:
                continue

            match message.sender:
                case Message.Sender.USER:
                    text += f"<{lc.REQUEST}>"
                case  Message.Sender.ASSISTANT:
                    text += f"<{lc.RESPONSE}>"

            text += "\n\n"
            if fragment.text:
                text += fragment.text

        return text

    @classmethod
    def chat_to_text(cls, chat: list[Message]) -> str:
        lines = []
        for msg in chat:
            lines.append(cls.message_to_text(msg))
            lines.append("")

        return "\n".join(lines)


class SimpleView2(SimpleView):
    title = lc.STANDARD_NO_EMPTY_LINE

    @classmethod
    def message_to_text(cls, message: Message) -> str:
        text = ""
        for fragment in message.fragments:
            if fragment.type != Message.Fragment.Type.BODY:
                continue

            match message.sender:
                case Message.Sender.USER:
                    text += f"<{lc.REQUEST}>"
                case Message.Sender.ASSISTANT:
                    text += f"<{lc.RESPONSE}>"

            text += "\n"
            if fragment.text:
                text += fragment.text

        return text

class SimpleView3(SimpleView):
    title = lc.STANDARD_ADDITIONAL_TIME

    @classmethod
    def message_to_text(cls, message: Message) -> str:
        text = ""
        dt_format = '%d.%m.%Y %H:%M:%S'
        for fragment in message.fragments:
            if fragment.type != Message.Fragment.Type.BODY:
                continue

            match message.sender:
                case Message.Sender.USER:
                    text += f"<{lc.REQUEST} ({lc.INSERTED_AT}: {message.inserted_datetime.strftime(dt_format)})>"
                case Message.Sender.ASSISTANT:
                    text += f"<{lc.RESPONSE} ({lc.INSERTED_AT}: {message.inserted_datetime.strftime(dt_format)})>"

            text += "\n"
            if fragment.text:
                text += fragment.text

        return text

class SimpleHtmlView(ChatViewBase):
    title = lc.STANDARD_ADDITIONAL_TIME
    type = ChatViewBase.Type.HTML4

    @classmethod
    def message_to_text(cls, message: Message) -> str:
        text = ""
        dt_format = '%d.%m.%Y %H:%M:%S'
        for fragment in message.fragments:
            if fragment.type != Message.Fragment.Type.BODY:
                continue

            match message.sender:
                case Message.Sender.USER:
                    text += f"<p class ='meta'>{lc.REQUEST_FROM} {message.inserted_datetime.strftime(dt_format)}</p>"
                    text += f"<p>{fragment.text}</p>"
                case Message.Sender.ASSISTANT:
                    text += f"<p class ='meta'>{lc.RESPONSE_FROM} {message.inserted_datetime.strftime(dt_format)}</p>"
                    text += f"<p>{fragment.text}</p>"

        return text

    @classmethod
    def chat_to_text(cls, chat: list[Message]) -> str:
        result: list[str] = [
        """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8" />
            <style type="text/css">
                body { font-family: 'Segoe UI', sans-serif; font-size: 14pt; color: #000000; }
                p { margin: 0; padding: 0; white-space: pre-wrap; }
                .meta { font-style: italic; color: #828282; }
                .right { text-align: right; }
            </style>
        </head>
        <body>
        """
        ]

        chat_length = len(chat)
        for n, msg in enumerate(chat):
            result.append(cls.message_to_text(msg))
            if n < chat_length - 1:
                result.append("<p><br/></p>")

        result.append("</body></html>")

        return "".join(result)


class SimpleMDView(ChatViewBase):
    title = lc.STANDARD
    type = ChatViewBase.Type.MARKDOWN

    @classmethod
    def message_to_text(cls, message: Message) -> str:
        text = ""
        for fragment in message.fragments:
            if fragment.type != Message.Fragment.Type.BODY:
                continue

            match message.sender:
                case Message.Sender.USER:
                    text += f"**{lc.REQUEST}**"
                case Message.Sender.ASSISTANT:
                    text += f"**{lc.RESPONSE}**"

            text += "\n\n"
            text += fragment.text
        return text

    @classmethod
    def chat_to_text(cls, chat: list[Message]) -> str:
        lines = []
        for msg in chat:
            lines.append(cls.message_to_text(msg))
            lines.append("")

        return "\n".join(lines)