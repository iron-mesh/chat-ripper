#
#  #
#    Copyright (c)
#    2026 Ivan Balakirev (www.ironmesh.ru)
#   #
#    Permission is hereby granted, free of charge, to any person obtaining a copy
#    of this software and associated documentation files (the "Software"), to deal
#    in the Software without restriction, including without limitation the rights
#    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#    copies of the Software, and to permit persons to whom the Software is
#    furnished to do so, subject to the following conditions:
#   #
#    The above copyright notice and this permission notice shall be included in all
#    copies or substantial portions of the Software.
#   #
#    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#    SOFTWARE.
#  #
import json
import os
from datetime import datetime
from functools import wraps
from typing import Optional

from PySide6.QtCore import QThread, Signal
from deepseek_tokenizer import ds_token

from config import Config
from core.hcore import DataHandlerBase
from core.hcore.exceptions import *
from core.hcore.types import *
from core.hcore.utils import word_count

supported_export_format_version = 3
__all__ = ["Calculator", "DeepseekDataHandler"]

class Calculator(QThread):
    chat_stats_changed = Signal()

    def __init__(self, msg_thread: list[Message], chat_stats: ChatStats,
                 count_chars: bool, count_words: bool, count_tokens: bool, parent = None):
        super().__init__(parent)
        self._message_thread = msg_thread
        self._chat_stats = chat_stats
        self._count_chars = count_chars
        self._count_words = count_words
        self._count_tokens = count_tokens

    def run(self):
        stats = self._chat_stats
        stats.reset_signal_int_values(True)

        with stats.mutex_locker():
            stats.thread_msg_count.value = len(self._message_thread)
            stats.thread_msg_count.status = SignalInt.Status.COMPLETED

        do_count_chars = self._count_chars
        do_count_words = self._count_words
        do_count_tokens = self._count_tokens

        def set_status(status: SignalInt.Status):
            with stats.mutex_locker():
                stats.msg_thread_files_token_count.value = status
                stats.msg_thread_files_size_bytes.value = status
                if do_count_chars:
                    stats.msg_thread_char_count_requests.status = status
                    stats.msg_thread_char_count_responses.status = status

                if do_count_words:
                    stats.msg_thread_word_count_requests.status = status
                    stats.msg_thread_word_count_responses.status = status

                if do_count_tokens:
                    stats.msg_thread_token_count_requests.status = status
                    stats.msg_thread_token_count_responses.status = status

        if not any([do_count_chars, do_count_words, do_count_tokens]):
            return

        set_status(SignalInt.Status.EVALUATION)

        self.chat_stats_changed.emit()

        processing_fragment_types = {Message.Fragment.Type.BODY,
                                     Message.Fragment.Type.FILES}

        for msg in self._message_thread:
            if self.isInterruptionRequested():
                break

            for fragment in msg.fragments:
                if fragment.type not in processing_fragment_types:
                    continue

                with stats.mutex_locker():
                    if fragment.type == Message.Fragment.Type.BODY:
                        if do_count_tokens:
                            if msg.sender == Message.Sender.USER:
                                stats.msg_thread_token_count_requests.value += len(ds_token.encode(fragment.text))
                            else:
                                stats.msg_thread_token_count_responses.value += len(ds_token.encode(fragment.text))

                        if do_count_words:
                            if msg.sender == Message.Sender.USER:
                                stats.msg_thread_word_count_requests.value += word_count(fragment.text)
                            else:
                                stats.msg_thread_word_count_responses.value += word_count(fragment.text)

                        if do_count_chars:
                            if msg.sender == Message.Sender.USER:
                                stats.msg_thread_char_count_requests.value += len(fragment.text)
                            else:
                                stats.msg_thread_char_count_responses.value += len(fragment.text)

                    elif fragment.type == Message.Fragment.Type.FILES:
                        for file in fragment.files:
                            stats.msg_thread_files_size_bytes.value += file.size
                            stats.msg_thread_files_token_count.value += file.token_usage

        set_status(SignalInt.Status.COMPLETED)
        self.chat_stats_changed.emit()


class DeepseekDataHandler(DataHandlerBase):
    _provider_name = "DeepSeek"

    def __init__(self, data_path: str) -> None:
        super().__init__(data_path)
        schema = {'chat_sessions', 'chat_session_index.json', 'manifest.json', 'user.json'}
        if not schema.issubset(set(e.name for e in os.scandir(data_path))):
            raise LoadingError(f"Cannot load data from [{data_path}]")

        try:
            with open(os.path.join(data_path, 'manifest.json'), 'r', encoding="utf-8") as f:
                manifest = json.load(f)
                if manifest["export_format_version"] != supported_export_format_version:
                    raise WrongDataVersion(str(manifest["export_format_version"]),
                                           str(supported_export_format_version))

            with open(os.path.join(data_path, 'chat_session_index.json'), 'r', encoding="utf-8") as f:
                self._chat_index = json.load(f)

        except WrongDataVersion:
            raise
        except Exception as e:
            raise LoadingError(f"Cannot load data from [{data_path}]") from e

        self._source_dir_path = data_path
        self._chat: Optional[dict] = None
        self._chat_stats: Optional[ChatStats] = None
        self._current_chat_num: Optional[int] = None
        self._msg_thread: Optional[list[Message]] = None
        self._calculator: Optional[Calculator] = None

    def get_data_stats(self) -> DataStats:
        return DataStats(
            path = self._source_dir_path,
            chat_count=len(self._chat_index),
            provider=self._provider_name
        )

    def get_chat_list(self) -> list[ChatInfo]:
        return [ChatInfo(title=chat["title"], pinned=chat["pinned"]) for chat in self._chat_index]

    def load_chat(self, index: int) -> ChatStats:
        req_chat_id = self._chat_index[index]["id"]
        chat_file_path = os.path.join(self._source_dir_path, "chat_sessions", f"{req_chat_id}.json")
        try:
            with open(chat_file_path, 'r', encoding="utf-8") as f:
                self._chat = json.load(f)

            chat_obj = self._chat
            self._chat_stats = ChatStats(
                pinned=chat_obj["pinned"],
                title=chat_obj["title"],
                total_msg_count=len(chat_obj["messages"]),
                inserted_datetime=datetime.fromisoformat(chat_obj["inserted_at"]),
                updated_datetime=datetime.fromisoformat(chat_obj["updated_at"])
            )
            self._current_chat_num = index
        except Exception as e:
            self._chat = None
            self._chat_stats = None
            self._current_chat_num = None
            raise LoadingError(f"Cannot load chat from file [{chat_file_path}]") from e
        finally:
            self._msg_thread = None

        return self._chat_stats

    @staticmethod
    def _ensure(chat_loaded = False, thread_stopped = False):
        def decorator(func):
            @wraps(func)
            def wrapper(self, *args, **kwargs):
                if thread_stopped and isinstance(self._calculator, Calculator) and self._calculator.isRunning():
                    self._calculator.requestInterruption()
                    self._calculator.wait()
                if chat_loaded and self._chat is None:
                    raise ChatNotLoaded("No chat loaded!")
                return func(self, *args, **kwargs)

            return wrapper
        return decorator

    @_ensure(chat_loaded = True)
    def get_chat_stats(self) -> ChatStats:
        return self._chat_stats

    @_ensure(chat_loaded = True)
    def get_loaded_chat_index(self) -> int:
        return self._current_chat_num

    @_ensure(chat_loaded = True)
    def get_message(self, index: int) -> Message:
        raw_message = self._chat["messages"][index]
        message = Message()
        message.inserted_datetime = datetime.fromisoformat(raw_message["inserted_at"])
        match raw_message["role"]:
            case "USER":
                message.sender = Message.Sender.USER
            case "ASSISTANT":
                message.sender = Message.Sender.ASSISTANT

        for f in raw_message["fragments"]:
            res_fragment = Message.Fragment()

            match f["type"]:
                case "REQUEST" | "RESPONSE":
                    res_fragment.type = res_fragment.Type.BODY
                    res_fragment.text = f["content"]
                case "THINK":
                    res_fragment.type = res_fragment.Type.REASONING
                    res_fragment.text = f["content"]
                case "TOOL_SEARCH":
                    res_fragment.type = res_fragment.Type.SEARCH
                    for sr in f["results"]:
                        res_fragment.search_result.append(
                            res_fragment.SearchResultItem(
                                url=sr["url"],
                                title=sr["title"],
                                snippet=sr["snippet"],
                            )
                        )
                case "TOOL_OPEN":
                    res_fragment.type = res_fragment.Type.READING
                    res_fragment.read_source = res_fragment.ReadSource(
                        url=f["url"],
                        title=f["title"],
                        snippet=f["snippet"],
                    )
                case "FILE":
                    res_fragment.type = res_fragment.Type.FILES
                    for file in f["files"]:
                        res_fragment.files.append(
                            res_fragment.File(
                                type = res_fragment.File.Type.IMAGE if file["is_image"] else res_fragment.File.Type.OTHER,
                                absolute_path=os.path.normpath(self._source_dir_path + os.sep + file["export_path"]),
                                size=file["file_size"],
                                token_usage=file["token_usage"]
                            )
                        )
                case _:
                    continue
            message.fragments.append(res_fragment)

        return message

    @_ensure(chat_loaded = True, thread_stopped=True)
    def extract_message_thread(self, msg_index: int) -> list[Message]:
        chat_messages = self._chat["messages"]
        id_map = { m["id"]: n for n, m in enumerate(chat_messages) }
        result = []
        while True:
            result.append(self.get_message(msg_index))
            if isinstance(chat_messages[msg_index]["parent_id"], int):
                msg_index = id_map[chat_messages[msg_index]["parent_id"]]
            else:
                break

        result.reverse()
        self._msg_thread = result

        self._calculator = Calculator(self._msg_thread, self._chat_stats,
                        count_chars=Config.calculate_chars.value,
                        count_words = Config.calculate_words.value,
                        count_tokens = Config.calculate_tokens.value
        )
        self._calculator.chat_stats_changed.connect(self.chat_stats_changed)
        self._calculator.finished.connect(self._on_calculation_finished)
        self._calculator.start()

        return self._msg_thread

    def get_message_thread(self) -> Optional[list[Message]]:
        return self._msg_thread

    def _on_calculation_finished(self):
        self._calculator.deleteLater()
        self._calculator = None

    @_ensure(thread_stopped = True)
    def prepare_remove(self):
        pass