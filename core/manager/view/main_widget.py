#  Copyright (c)
#  2026 Ivan Balakirev (www.ironmesh.ru)
#
#  Permission is hereby granted, free of charge, to any person obtaining a copy
#  of this software and associated documentation files (the "Software"), to deal
#  in the Software without restriction, including without limitation the rights
#  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#  copies of the Software, and to permit persons to whom the Software is
#  furnished to do so, subject to the following conditions:
#
#  The above copyright notice and this permission notice shall be included in all
#  copies or substantial portions of the Software.
#
#  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#  SOFTWARE.
import sys
from enum import IntEnum
from typing import Optional
from dataclasses import fields

from PySide6.QtCore import Signal, QStringListModel
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QWidget, QMenu

from PyUB.Types import LangConstant, Helper
from PyUB.bases import Singleton
from .forms.ui_main_widget import Ui_Form
from ...hcore.types import DataStats, ChatStats, SignalInt
from core.manager.view import langconsts as lc


class MainWidget(Singleton, QWidget):

    class LoadRequest(IntEnum):
        ZIP_ARCHIVE = 0
        DIRECTORY = 1
        FILE = 2

    load_requested = Signal(LoadRequest)
    recent_requested = Signal(str)

    def __init__(self):
        super().__init__()
        self.ui = Ui_Form()
        self.ui.setupUi(self)

        self._chat_stats = None
        self._data_stats = None
        self.ui.webEngineView.page().renderProcessTerminated.connect(self._on_render_process_terminated)
        self.ui.webEngineView.renderProcessTerminated.connect(self._on_render_process_terminated)
        self.ui.load_data_btn.clicked.connect(self._on_load_data)
        self.ui.load_data_extra_btn.clicked.connect(self._on_load_data_extra_btn)

        self._recents_list_model = QStringListModel()

        self.ui.view_info_btn.setVisible(False)
        self.ui.tabWidget.setCurrentIndex(0)

    def _on_render_process_terminated(termination_status, exit_code):
        print(f"!!! Процесс рендеринга упал !!!")
        print(f"Статус: {termination_status}")  # Показывает причину (например, нехватка памяти)
        print(f"Код выхода: {exit_code}")

    def _on_load_data(self):
        menu = QMenu(self)
        menu.aboutToHide.connect(menu.deleteLater)

        menu.addAction(lc.FROM_ZIP_ARCHIVE()).triggered.connect(
            lambda: self.load_requested.emit(self.LoadRequest.ZIP_ARCHIVE)
        )
        menu.addAction(lc.FROM_DIRECTORY()).triggered.connect(
            lambda: self.load_requested.emit(self.LoadRequest.DIRECTORY)
        )
        menu.addAction(lc.FROM_FILE()).triggered.connect(
            lambda: self.load_requested.emit(self.LoadRequest.FILE)
        )
        menu.popup(QCursor.pos())

    def update_stats_view(self):

        if not (self._chat_stats and self._data_stats):
            return


        def int2text(i: int) -> str:
            return f"{i:_}".replace("_", " ")

        dt_format = '%d.%m.%Y %H:%M:%S'
        stats = self.chat_stats
        lines = []

        # chat stats
        lines.append(f"## {lc.DETAILS_OF_SELECTED_CHAT}")

        with stats.mutex_locker():
            if stats.inserted_datetime:
                lines.append(f"**{lc.INSERTED_AT}**: {stats.inserted_datetime.strftime(dt_format)}")
            if stats.updated_datetime:
                lines.append(f"**{lc.UPDATED_AT}**: {stats.updated_datetime.strftime(dt_format)}")
            if stats.total_msg_count:
                lines.append(f"**{lc.TOTAL_MSG_IN_CHAT}**: {int2text(stats.total_msg_count)}")
            if stats.thread_msg_count.value:
                lines.append(f"### {lc.MESSAGE_THREAD}")
                lines.append(f"**{lc.MSGS_IN_THREAD}**: {int2text(stats.thread_msg_count.value)}")

            def output_signal_int(lines: list[str], label: LangConstant, signal_int: SignalInt):
                match signal_int.status:
                    case SignalInt.Status.HIDDEN:
                        return
                    case SignalInt.Status.EVALUATION:
                        lines.append(f">**{label}**: *{lc.CALCULATING}...*")
                    case SignalInt.Status.COMPLETED:
                        lines.append(f">**{label}**: *{int2text(signal_int.value)}*")

            def output_signal_int_sum(lines: list[str], label: LangConstant, signal_int: SignalInt, signal_int2: SignalInt):
                if (signal_int.status == SignalInt.Status.HIDDEN or
                        signal_int2.status == SignalInt.Status.HIDDEN):
                    return
                elif (signal_int.status == SignalInt.Status.EVALUATION or
                      signal_int2.status == SignalInt.Status.EVALUATION):
                    lines.append(f">**{label}**: *{lc.CALCULATING}...*")
                elif (signal_int.status == SignalInt.Status.COMPLETED and
                      signal_int2.status == SignalInt.Status.COMPLETED):
                    lines.append(f">**{label}**: *{int2text(signal_int.value + signal_int2.value)}*")

            show_responses = any(getattr(stats, f.name).status != SignalInt.Status.HIDDEN\
                   for f in fields(stats) if f.name.endswith("_requests"))
            if show_responses:
                lines.append(f"\n**{lc.REQUESTS}**")

            output_signal_int(lines, lc.TOKENS, stats.msg_thread_token_count_requests)
            output_signal_int(lines, lc.WORDS, stats.msg_thread_word_count_requests)
            output_signal_int(lines, lc.CHARACTERS, stats.msg_thread_char_count_requests)

            show_requests = any(getattr(stats, f.name).status != SignalInt.Status.HIDDEN \
                   for f in fields(stats) if f.name.endswith("_responses"))
            if show_requests:
                lines.append(f"\n**{lc.RESPONSES}**")

            output_signal_int(lines, lc.TOKENS, stats.msg_thread_token_count_responses)
            output_signal_int(lines, lc.WORDS, stats.msg_thread_word_count_responses)
            output_signal_int(lines, lc.CHARACTERS, stats.msg_thread_char_count_responses)

            if show_responses or show_requests:
                lines.append(f"\n**{lc.TOTAL}**")
            output_signal_int_sum(lines, lc.TOKENS,
                                  stats.msg_thread_token_count_responses,
                                  stats.msg_thread_token_count_requests)
            output_signal_int_sum(lines, lc.WORDS,
                                  stats.msg_thread_word_count_responses,
                                  stats.msg_thread_word_count_requests)
            output_signal_int_sum(lines, lc.CHARACTERS,
                                  stats.msg_thread_char_count_responses,
                                  stats.msg_thread_char_count_requests)

            #data stats
            lines.append(f"## {lc.DETAILS_OF_IMPORTED_DATA}")
            if self.data_stats:
                if self.data_stats.path:
                    lines.append(f"**{lc.SOURCE}**: {self.data_stats.path}")
                if self.data_stats.chat_count:
                    lines.append(f"**{lc.TOTAL_CHATS}**: {int2text(self.data_stats.chat_count)}")
                if self.data_stats.provider:
                    lines.append(f"**{lc.PROVIDER}**: {self.data_stats.provider}")

            self.ui.stats_richtext.setMarkdown(
                '\n\n'.join(lines)
            )

    def retranslate(self):
        self.ui.retranslateUi(self)
        self.update_stats_view()

    @property
    def data_stats(self) -> Optional[DataStats]:
        return self._data_stats

    @data_stats.setter
    def data_stats(self, data_stats: DataStats):
        self._data_stats = data_stats
        self.update_stats_view()

    @property
    def chat_stats(self) -> Optional[ChatStats]:
        return self._chat_stats

    @chat_stats.setter
    def chat_stats(self, chat_stats: ChatStats):
        self._chat_stats = chat_stats
        self.update_stats_view()

    @property
    def recent_list_model(self) -> QStringListModel:
        return self._recents_list_model

    def _on_load_data_extra_btn(self):
        menu = QMenu(self)
        menu.aboutToHide.connect(menu.deleteLater)

        if self._recents_list_model.rowCount() == 0:
            action = menu.addAction(lc.NO_RECENTS())
            action.setEnabled(False)

        model = self._recents_list_model
        for s in model.stringList():
            menu.addAction(s)

        menu.triggered.connect(lambda action: self.recent_requested.emit(action.text()))
        menu.popup(QCursor.pos())
