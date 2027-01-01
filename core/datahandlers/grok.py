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
from datetime import datetime, timezone
from functools import wraps
from typing import Optional
from config import Config
from core.hcore import DataHandlerBase
from core.hcore.exceptions import *
from core.hcore.types import *
from core.datahandlers.deepseek import Calculator


class GrokDataHandler(DataHandlerBase):
    convention = ProviderConvention(
        accept_dir=True,
        accept_file=True
    )

    def __init__(self, data_path: str) -> None:
        super().__init__(data_path)

        try:
            target_filepath = ""
            if os.path.isdir(data_path):
                data_detected = False
                dir_schema = {'prod-grok-backend.json', 'prod-mc-auth-mgmt-api.json', 'prod-mc-billing.json'}

                for dirpath, dirnames, filenames in os.walk(data_path):
                    if dir_schema.issubset(set(filenames)):
                        data_detected = True
                        target_filepath = os.path.join(dirpath, 'prod-grok-backend.json')
                        break

                if not data_detected:
                    raise RuntimeError("Required files not found!")
            else:
                target_filepath = data_path

            with open(target_filepath, 'r', encoding="utf-8") as f:
                data = json.load(f)
                if set(data.keys()) != {"conversations", "projects", "tasks", "media_posts"}:
                    raise RuntimeError(f"File {target_filepath} does not contain valid data")
                self._conversations = data["conversations"]

        except Exception as e:
            raise LoadingError(f"Cannot load data from [{data_path}]") from e

        self._source_dir_path = data_path
        self._chat_stats: Optional[ChatStats] = None
        self._current_chat_index: Optional[int] = None
        self._msg_thread: Optional[list[Message]] = None
        self._calculator: Optional[Calculator] = None

    def get_data_stats(self) -> DataStats:
        return DataStats(
            path = self._source_dir_path,
            chat_count=len(self._conversations),
            provider="Grok"
        )

    def get_chat_list(self) -> list[ChatInfo]:
        result = []
        for chat in self._conversations:
            result.append(
                ChatInfo(
                    title=chat["conversation"]["title"],
                    pinned=chat["conversation"]["starred"],
                )
            )
        return result

    def load_chat(self, index: int) -> ChatStats:
        try:
            chat_metadata = self._conversations[index]["conversation"]
            self._chat_stats = ChatStats(
                pinned=chat_metadata["starred"],
                title=chat_metadata["title"],
                total_msg_count=len(self._conversations[index]["responses"]),
                inserted_datetime=datetime.fromisoformat(chat_metadata["create_time"]),
                updated_datetime=datetime.fromisoformat(chat_metadata["modify_time"])
            )
            self._current_chat_index = index
        except Exception as e:
            self._chat_stats = None
            self._current_chat_index = None
            raise LoadingError(f"Cannot load chat with index [{index}]") from e
        finally:
            self._msg_thread = None

        return self._chat_stats

    @staticmethod
    def _ensure( thread_stopped = False):
        def decorator(func):
            @wraps(func)
            def wrapper(self, *args, **kwargs):
                if thread_stopped and isinstance(self._calculator, Calculator) and self._calculator.isRunning():
                    self._calculator.requestInterruption()
                    self._calculator.wait()
                return func(self, *args, **kwargs)

            return wrapper
        return decorator

    def get_chat_stats(self) -> ChatStats:
        return self._chat_stats

    def get_loaded_chat_index(self) -> int:
        return self._current_chat_index

    def get_message(self, index: int) -> Message:
        raw_message = self._conversations[self._current_chat_index]["responses"][index]["response"]
        message = Message()
        create_time = raw_message["create_time"]["$date"]["$numberLong"]
        message.inserted_datetime = datetime.fromtimestamp(int(create_time) / 1000, tz=timezone.utc)
        match raw_message["sender"].lower():
            case "human":
                message.sender = Message.Sender.USER
            case "assistant":
                message.sender = Message.Sender.ASSISTANT

        res_fragment = Message.Fragment(
            type=Message.Fragment.Type.BODY,
            text=raw_message["message"]
        )
        message.fragments.append(res_fragment)
        return message

    @_ensure(thread_stopped=True)
    def extract_message_thread(self, msg_index: int) -> list[Message]:
        chat_messages = self._conversations[self._current_chat_index]["responses"]
        id_map = { m["response"]["_id"]: n for n, m in enumerate(chat_messages) }
        result = []
        while True:
            result.append(self.get_message(msg_index))
            if chat_messages[msg_index]["response"]["parent_response_id"] not in id_map:
                break
            else:
                msg_index = id_map[chat_messages[msg_index]["response"]["parent_response_id"]]

        result.reverse()
        self._msg_thread = result

        self._calculator = Calculator(self._msg_thread, self._chat_stats,
                        count_chars=Config.calculate_chars.value,
                        count_words = Config.calculate_words.value,
                        count_tokens = False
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