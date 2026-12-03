from abc import ABC, abstractmethod
from enum import IntEnum
from typing import Iterable

from .types import Message
from PyUB.Types import  LangConstant
from ..manager.view import langconsts as lc


class ChatViewBase(ABC):
    class Type(IntEnum):
        PLAIN_TEXT = 0
        HTML4 = 1
        MARKDOWN = 2
        HTML5 = 3

    title: LangConstant | str = lc.UNTITLED
    type: Type = Type.PLAIN_TEXT

    @classmethod
    @abstractmethod
    def chat_to_text(cls, chat: Iterable[Message]) -> str:
        pass
