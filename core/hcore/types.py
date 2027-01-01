from dataclasses import dataclass, field, fields
from datetime import datetime
from enum import Enum, IntEnum
from typing import Callable, Optional, Any

__all__ = ["DataStats", "Message", "ChatStats", "ChatInfo", "SignalInt", "ProviderConvention"]

from PySide6.QtCore import QMutex, QMutexLocker


@dataclass
class DataStats:
    path: str
    chat_count: int = 0
    provider: Optional[str] = None

@dataclass
class Message:

    class Sender(Enum):
        USER = 0
        ASSISTANT = 1

    @dataclass
    class Fragment:

        class Type(Enum):
            REASONING = 0
            SEARCH = 1
            FILES = 2
            READING = 3
            BODY = 4

        @dataclass
        class ReadSource:
            url: Optional[str] = None
            title: Optional[str] = None
            snippet: Optional[str] = None

        @dataclass
        class SearchResultItem:
            url: Optional[str] = None
            title: Optional[str] = None
            snippet: Optional[str] = None

        @dataclass
        class File:
            class Type(Enum):
                OTHER = 0
                IMAGE = 1
                SOUND = 2
                VIDEO = 3
                TEXT = 4
            type: Type = Type.OTHER
            size: int = -1
            token_usage: int = -1
            absolute_path: Optional[str] = None

        type: Type = Type.BODY
        text: Optional[str] = None
        read_source: Optional[ReadSource] = None
        search_result: list[SearchResultItem] = field(default_factory=list)
        files: list[File] = field(default_factory=list)
        extra_data: Optional[Any] = None

    sender: Sender = Sender.USER
    inserted_datetime: datetime = field(default_factory=datetime.now)
    fragments: list[Fragment] = field(default_factory=list)
    extra_data: Optional[Any] = None

@dataclass
class BaseData:

    def __post_init__(self):
        self._callback_func = None
        self._is_handler_exec_blocked = False

    def set_attr_changed_handler(self, callback_func: Callable):
        if not isinstance(callback_func, Callable):
            raise TypeError("Arg [callback_func] must be callable")
        self._callback_func = callback_func

    def exec_attr_changed_handler(self):
        if (hasattr(self, "_callback_func") and
                isinstance(self._callback_func, Callable) and
                not self._is_handler_exec_blocked):
            self._callback_func()

    def block_handler_exec(self, state:bool):
        self._is_handler_exec_blocked = state

    def __setattr__(self, key, value):
        super().__setattr__(key, value)
        self.exec_attr_changed_handler()

@dataclass
class SignalInt(BaseData):
    class Status(IntEnum):
        HIDDEN = 0
        EVALUATION = 1
        COMPLETED = 2

    status: Status = Status.HIDDEN
    value: int = 0

@dataclass
class ChatStats(BaseData):

    msg_thread_token_count_requests: SignalInt = field(default_factory=SignalInt)
    msg_thread_token_count_responses: SignalInt = field(default_factory=SignalInt)
    msg_thread_word_count_requests: SignalInt = field(default_factory=SignalInt)
    msg_thread_word_count_responses: SignalInt = field(default_factory=SignalInt)
    msg_thread_char_count_requests: SignalInt = field(default_factory=SignalInt)
    msg_thread_char_count_responses: SignalInt = field(default_factory=SignalInt)
    msg_thread_files_size_bytes: SignalInt = field(default_factory=SignalInt)
    msg_thread_files_token_count: SignalInt = field(default_factory=SignalInt)
    msg_thread_files_amount: SignalInt = field(default_factory=SignalInt)
    thread_msg_count: SignalInt = field(default_factory=SignalInt)
    total_msg_count: int = 0
    inserted_datetime: datetime = None
    updated_datetime: datetime = None
    title: Optional[str] = None
    pinned: Optional[bool] = None

    def reset_signal_int_values(self, hide_values = False):
        with self.mutex_locker():
            for f in fields(self):
                attr = getattr(self, f.name)
                if isinstance(attr, SignalInt):
                    attr.value = 0
                    if hide_values:
                        attr.status = SignalInt.Status.HIDDEN

    def __post_init__(self):
        super().__post_init__()
        self._mutex = QMutex()
        for f in fields(self):
            if isinstance(getattr(self, f.name), BaseData):
                getattr(self, f.name).set_attr_changed_handler(self.exec_attr_changed_handler)

    def mutex_locker(self) -> QMutexLocker:
        return QMutexLocker(self._mutex)

@dataclass
class ChatInfo:
    title: str = ""
    pinned: bool = False

@dataclass
class ProviderConvention:
    accept_file: bool = False
    accept_dir: bool = True