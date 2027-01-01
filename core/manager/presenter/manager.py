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

import hashlib
import importlib
import json
import os
import shutil
import tempfile
import traceback
import urllib
import zipfile
from inspect import isclass
from itertools import count
from typing import Literal, Optional

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import QFileDialog, QMessageBox, QMenu

import customviews
from PyUB.Types import Helper
from PyUB.utils import retranslate_nested_langconstants
from config import Config
from core.datahandlers import all_handlers
from core.hcore import DataHandlerBase
from core.hcore.exceptions import WrongDataVersion, LoadingError
from core.manager import manager_config as mconfig
from core.manager.presenter import settings_manager as sm
from core.manager.view import chat_views
from core.manager.view.fragments_widget import FragmentsWidget
from core.manager.view.main_widget import MainWidget
from core.manager.view.select_chats_dialog import SelectChatsDialog
from core.manager.view.select_msg_dialog import SelectMsgDialog

main_widget = MainWidget.instance() if MainWidget.instance() is not None else MainWidget()
helper = Helper()
temp_webpages = {}
temp_directory = None
custom_view_modules = {}
data_handler: Optional[DataHandlerBase] = None

from core.hcore.chatviewbase import ChatViewBase
from core.manager.view import langconsts as lc


def _on_load_data(req_type: MainWidget.LoadRequest):
    global main_widget, temp_directory

    data_path = ""

    if req_type == MainWidget.LoadRequest.ZIP_ARCHIVE:
        archive_path = QFileDialog.getOpenFileName(parent=main_widget,
                                                   caption=lc.SELECT_ARCHIVE_CAPTION(),
                                                   filter=lc.SELECT_ARCHIVE_FILTER())
        if not archive_path[0]:
            return

        if Config.archive_unpacking_place.value == 0: # temporary folder
            if not temp_directory:
                try:
                    temp_directory = tempfile.mkdtemp(prefix=mconfig.TEMP_DIR_PREFIX)
                except:
                    QMessageBox.warning(main_widget,
                                        f"{lc.ERROR}!",
                                        f"{lc.CANNOT_CREATE_TEMP_DIR}!")
                    return

            dir_for_unpacking = temp_directory
        else: # specified folder
            if not Config.unpacked_archives_folder.value or \
                    not os.path.exists(Config.unpacked_archives_folder.value):
                QMessageBox.warning(main_widget,
                                    f"{lc.ERROR}!",
                                    f"{lc.FOLDER_FOR_UNPACKS_NOT_SPECIFIED_OR_EXIST}!")
                return
            dir_for_unpacking = Config.unpacked_archives_folder.value

        new_dir_name = os.path.basename(archive_path[0])[:-4]
        existing_dir_names = [e.name for e in os.scandir(dir_for_unpacking) if e.is_dir()]

        if new_dir_name in existing_dir_names:
            for i in count():
                tested_new_name = f"{new_dir_name} ({i + 1})"
                if tested_new_name not in existing_dir_names:
                    new_dir_name = tested_new_name
                    break

        unpacking_folder_path = os.path.join(dir_for_unpacking, new_dir_name)
        try:
            with zipfile.ZipFile(archive_path[0], mode="r") as zip_file:
                zip_file.extractall(unpacking_folder_path)
        except Exception as e:
            QMessageBox.warning(main_widget,
                                f"{lc.ERROR}!",
                                f"{lc.CANNOT_UNPACK_ARCHIVE}!")
            shutil.rmtree(unpacking_folder_path, ignore_errors=True)
            return
        data_path = unpacking_folder_path

    elif req_type == MainWidget.LoadRequest.DIRECTORY:
        data_path = QFileDialog.getExistingDirectory(parent=main_widget,
                                                     caption=lc.SELECT_EXISTING_FOLDER())
    elif req_type == MainWidget.LoadRequest.FILE:
        data_path = QFileDialog.getOpenFileName(parent=main_widget,
                                                caption=lc.SELECT_EXISTING_FOLDER(),
                                                filter=f"{lc.ANY_FILE} (*)")[0]

    if data_path:
        _load_from(data_path)


def _load_from(path: str) -> None:
    if not os.path.exists(path):
        QMessageBox.warning(main_widget,
                            f"{lc.ERROR}!",
                            lc.FOLDER_DOESNT_EXIST().format(path))
        return

    global data_handler
    if data_handler:
        data_handler.prepare_remove()
        data_handler.deleteLater()
        data_handler = None

    is_path_to_file = os.path.isfile(path)
    is_path_to_dir = os.path.isdir(path)

    for handler in all_handlers:
        try:
            if (is_path_to_dir and handler.convention.accept_dir) or \
                (is_path_to_file and handler.convention.accept_file):
                data_handler = handler(path)
        except WrongDataVersion as exc:
            QMessageBox.warning(main_widget,
                                f"{lc.ERROR}!",
                                lc.WRONG_DATA_VERSION().format(exc.current_version(), exc.required_version())
                                )
            break
        except LoadingError:
            pass

    if not data_handler:
        QMessageBox.warning(main_widget,
                            f"{lc.ERROR}!",
                            lc.CANNOT_LOAD_DATA_FROM_DIR().format(path))
        return

    string_list = main_widget.recent_list_model.stringList()
    if path not in string_list:
        string_list.insert(0, path)
        main_widget.recent_list_model.setStringList(string_list)

    chat_list = [(n, chat) for n, chat in enumerate(data_handler.get_chat_list())]
    sorted_chat_list = sorted(chat_list, key=lambda c: c[1].pinned, reverse=True)
    main_widget.ui.chat_list_comboBox.blockSignals(True)
    main_widget.ui.chat_list_comboBox.clear()
    for index, chat in sorted_chat_list:
        main_widget.ui.chat_list_comboBox.addItem(
            f"📌{chat.title}" if chat.pinned else chat.title,
            index
        )
    main_widget.ui.chat_list_comboBox.blockSignals(False)
    if not main_widget.ui.select_last_msg_btn.isEnabled() \
            and main_widget.ui.chat_list_comboBox.count() > 0:
        main_widget.ui.select_last_msg_btn.setEnabled(True)

    _on_chat_changed()
    main_widget.data_stats = data_handler.get_data_stats()
    data_handler.chat_stats_changed.connect(main_widget.update_stats_view)

def _on_chat_changed():
    chat_index = main_widget.ui.chat_list_comboBox.currentData(Qt.ItemDataRole.UserRole)
    try:
        data_handler.load_chat(chat_index)
        main_widget.chat_stats = data_handler.get_chat_stats()
    except Exception as e:
        QMessageBox.warning(main_widget,
                            f"{lc.ERROR}!",
                            lc.CHAT_LOADING_FAILED())

    main_widget.ui.chat_text_plain_text.clear()
    main_widget.ui.chat_text_rich_text.clear()
    main_widget.ui.webEngineView.setHtml("")

def _on_select_last_msg():
    dialog = SelectMsgDialog(main_widget)
    dialog.setWindowTitle(lc.SELECT_LAST_MSG_TITLE())

    dialog.set_minimum(1)
    dialog.set_maximum(data_handler.get_chat_stats().total_msg_count)
    dialog.set_value(dialog.get_maximum())

    def output_msg(index: int):
        text = ""
        index = index - 1

        try:
            message = data_handler.get_message(index)
            text += f"<{lc.REQUEST}>" if message.sender == message.Sender.USER else f"<{lc.RESPONSE}>"
            for fragment in message.fragments:
                if fragment.type == fragment.Type.BODY:
                    text += "\n"
                    if fragment.text:
                        text += fragment.text
                    text += 2 * "\n"
                    break
        except Exception:
            text = lc.COULDNOT_GET_MESSAGE()
            text += 2*"\n"
            text += f"{lc.EXCEPTION_MESSAGE}:\n{traceback.format_exc()}"
        dialog.set_plain_text(text)

    dialog.curr_msg_changed.connect(output_msg)
    output_msg(dialog.get_value())

    if sm.settings.contains("last_msg_dialog_sizes"):
        dialog.setGeometry(sm.settings.value("last_msg_dialog_sizes"))

    result = dialog.exec()

    sm.settings.setValue("last_msg_dialog_sizes", dialog.geometry())

    if result:
        data_handler.extract_message_thread(dialog.get_value() - 1)
        _on_output_selected_message_chain()
    dialog.deleteLater()

def _on_output_selected_message_chain():
    if not (data_handler and data_handler.get_message_thread()):
        return

    view: ChatViewBase = main_widget.ui.view_options_comboBox.currentData()

    def get_key(s: str) -> str:
        if len(s) <= 2_000:
            meta = s
        else:
            meta = f"{len(s)}_{s[:1000]}_{s[-1000:]}"
        return hashlib.md5(meta.encode("utf-8")).hexdigest()

    try:
        result_text = view.chat_to_text(data_handler.get_message_thread())
    except Exception as e:
        result_text = f"{lc.VIEW_USING_FAILED}:\n\n{traceback.format_exc()}"
        main_widget.ui.stackedWidget.setCurrentIndex(0)
        main_widget.ui.chat_text_plain_text.setPlainText(result_text)
        return

    if view.type == ChatViewBase.Type.PLAIN_TEXT:
        main_widget.ui.stackedWidget.setCurrentIndex(0)
        main_widget.ui.chat_text_plain_text.setPlainText(result_text)
    elif view.type in (ChatViewBase.Type.MARKDOWN, ChatViewBase.Type.HTML4):
        main_widget.ui.stackedWidget.setCurrentIndex(1)
        if view.type == ChatViewBase.Type.HTML4:
            main_widget.ui.chat_text_rich_text.setHtml(result_text)
        elif view.type == ChatViewBase.Type.MARKDOWN:
            main_widget.ui.chat_text_rich_text.setMarkdown(result_text)
    else:
        main_widget.ui.stackedWidget.setCurrentIndex(2)
        LIMIT_LENGTH = 2 * 1024 * 1024 - 50_000
        if len(urllib.parse.quote(result_text)) < LIMIT_LENGTH:
            main_widget.ui.webEngineView.setHtml(result_text)
        else:
            key = get_key(result_text)
            if key not in temp_webpages:
                with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as f:
                    f.write(result_text)
                    temp_webpages[key] = f.name
            main_widget.ui.webEngineView.load(QUrl.fromLocalFile(temp_webpages[key]))

def _on_update_slicing_fragments():
    if not data_handler.get_message_thread():
        QMessageBox.warning(main_widget,
                            f"{lc.ERROR}!", f"{lc.MSG_CHAIN_EMPTY_ERROR}!")
        return

    view: ChatViewBase = main_widget.ui.view_options_comboBox.currentData()
    if view.type != ChatViewBase.Type.PLAIN_TEXT:
        QMessageBox.warning(main_widget, f"{lc.ERROR}!",
                            f"{lc.VIEW_TYPE_ERROR}!")
        return

    fw = FragmentsWidget(messages=data_handler.get_message_thread(),
                         view=view,
                         fragment_length=main_widget.ui.fragment_length_spinBox.value(),
                         parent=main_widget.ui.fragments_scrollArea)
    main_widget.ui.fragments_scrollArea.setWidget(fw)

def _on_reload_views():
    importlib.reload(chat_views)

    import_report = customviews.import_modules()
    if not import_report.is_success:
        QMessageBox.warning(main_widget, f"{lc.WARNING}!",
                            lc.CANNOT_IMPORT_MODULES_WITH_VIEWS().format(", ".join(import_report.trouble_modules)))

    main_widget.ui.view_options_comboBox.clear()
    module_list = [chat_views]
    module_list.extend(customviews.view_modules)
    trouble_views = []
    for module in module_list:
        for name, attr in vars(module).items():
            if name.startswith("__"):
                continue
            if isclass(attr) and issubclass(attr, ChatViewBase) and attr is not ChatViewBase:
                try:
                    if attr.type == ChatViewBase.Type.PLAIN_TEXT:
                        view_type = lc.PLAIN_TEXT()
                    elif attr.type == ChatViewBase.Type.HTML4:
                        view_type = f"{lc.HTML}4"
                    elif attr.type == ChatViewBase.Type.HTML5:
                        view_type = f"{lc.HTML}5"
                    elif attr.type == ChatViewBase.Type.MARKDOWN:
                        view_type = lc.MARKDOWN()
                    else:
                        trouble_views.append(str(attr))
                        continue
                    main_widget.ui.view_options_comboBox.addItem(f"{attr.title} ({view_type})", attr)
                except Exception as e:
                    trouble_views.append(str(attr))
    if trouble_views:
        QMessageBox.warning(main_widget, f"{lc.WARNING}!",
                            f"{lc.CANNOT_USE_THESE_VIEWS}: {", ".join(trouble_views)}")


    _on_output_selected_message_chain()

def _handle_extra_action(operation:Literal["export_selected_chats", "save_as_md", "save_as_text", "save_as_html", "save_to_clipboard"]):
    view = main_widget.ui.view_options_comboBox.currentData()
    if operation == "save_to_clipboard":
        clipboard = QGuiApplication.clipboard()
        match view.type:
            case ChatViewBase.Type.PLAIN_TEXT:
                clipboard.setText(main_widget.ui.chat_text_plain_text.toPlainText())
            case ChatViewBase.Type.MARKDOWN:
                clipboard.setText(main_widget.ui.chat_text_rich_text.toMarkdown())
            case ChatViewBase.Type.HTML4 | ChatViewBase.Type.HTML5:
                try:
                    clipboard.setText(view.chat_to_text(data_handler.get_message_thread()))
                except Exception as e:
                    clipboard.setText(f"{lc.VIEW_USING_FAILED}:\n\n{traceback.format_exc()}")
    elif operation == "export_selected_chats":
        dialog = SelectChatsDialog(main_widget)
        if sm.settings.contains("select_chats_dialog_sizes"):
            dialog.setGeometry(sm.settings.value("select_chats_dialog_sizes"))
        dialog.set_items([chat["title"] for chat in data])
        result = dialog.exec()
        sm.settings.setValue("select_chats_dialog_sizes", dialog.geometry())
        if result:
            selected_indexes = dialog.selected_indexes()
            if len(selected_indexes) > 0:
                filepath = QFileDialog.getSaveFileName(
                    main_widget,
                    lc.SAVE_SELECTED_CHATS(),
                    filter=lc.OPEN_DATA_FILTER())[0]
                if filepath:
                    with open(filepath, "w", encoding="utf-8") as f:
                        json.dump([data[i] for i in selected_indexes], f, ensure_ascii=False)

            else:
                QMessageBox.warning(main_widget, f"{lc.ERROR}!", lc.NO_CHATS_SELECTED())
        dialog.deleteLater()

    else:
        filepath = ""
        saving_text = ""
        match operation:
            case "save_as_md":
                filepath = QFileDialog.getSaveFileName(
                    main_widget,
                    f"{lc.SAVE_MSG_THREAD_AS} {lc.MARKDOWN}",
                    filter=f"{lc.MARKDOWN} (*.md)")[0]
                saving_text = main_widget.ui.chat_text_rich_text.toMarkdown()
            case "save_as_text":
                filepath = QFileDialog.getSaveFileName(
                    main_widget,
                    f"{lc.SAVE_MSG_THREAD_AS} {lc.PLAIN_TEXT}",
                    filter=f"{lc.PLAIN_TEXT} (*.txt)")[0]
                saving_text = main_widget.ui.chat_text_plain_text.toPlainText()
            case "save_as_html":
                filepath = QFileDialog.getSaveFileName(
                    main_widget,
                    f"{lc.SAVE_MSG_THREAD_AS} {lc.HTML}",
                    filter=f"{lc.HTML} (*.html)")[0]
                try:
                    saving_text = view.chat_to_text(data_handler.get_message_thread())
                except Exception as e:
                    saving_text = f"{lc.VIEW_USING_FAILED}:\n\n{traceback.format_exc()}"
        if filepath:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(saving_text)

def _on_extra_actions():
    menu = QMenu(main_widget)

    action = menu.addAction(lc.SAVE_MSG_THREAD_CLIPBOARD())
    action.triggered.connect(lambda: _handle_extra_action("save_to_clipboard"))
    action.setEnabled(bool(data_handler.get_message_thread()))

    # action = menu.addAction(lc.SELECT_AND_EXPORT_CHATS())
    # action.triggered.connect(lambda: _handle_extra_action("export_selected_chats"))
    # action.setEnabled(data is not None)

    action = menu.addAction("")
    view: ChatViewBase = main_widget.ui.view_options_comboBox.currentData()
    action.setEnabled(bool(data_handler.get_message_thread()))
    match view.type:
        case ChatViewBase.Type.PLAIN_TEXT:
            action.setText(f"{lc.SAVE_MSG_THREAD_AS} {lc.PLAIN_TEXT}")
            action.triggered.connect(lambda: _handle_extra_action("save_as_text"))
        case ChatViewBase.Type.MARKDOWN:
            action.setText(f"{lc.SAVE_MSG_THREAD_AS} {lc.MARKDOWN}")
            action.triggered.connect(lambda: _handle_extra_action("save_as_md"))
        case ChatViewBase.Type.HTML4 | ChatViewBase.Type.HTML5:
            action.setText(f"{lc.SAVE_MSG_THREAD_AS} {lc.HTML}")
            action.triggered.connect(lambda: _handle_extra_action("save_as_html"))

    menu.aboutToHide.connect(menu.deleteLater)
    menu.popup(QCursor.pos())

def _on_retranslate():
    retranslate_nested_langconstants(lc)
    main_widget.retranslate()
    _on_reload_views()

def _on_cleanup():
    if temp_webpages:
        for page in temp_webpages.values():
            if not os.path.exists(page):
                continue
            try:
                os.remove(page)
            except Exception as e:
                pass

    if temp_directory:
        shutil.rmtree(temp_directory, ignore_errors=True)


# init
helper.plugin_language_changing.connect(_on_retranslate)
helper.app_closing.connect(_on_cleanup)
helper.plugin_deactivating.connect(_on_cleanup)
main_widget.ui.view_options_comboBox.currentIndexChanged.connect(_on_output_selected_message_chain)
main_widget.load_requested.connect(_on_load_data)
main_widget.recent_requested.connect(_load_from)
main_widget.ui.chat_list_comboBox.currentIndexChanged.connect(_on_chat_changed)
main_widget.ui.select_last_msg_btn.clicked.connect(_on_select_last_msg)
main_widget.ui.update_fragments_btn.clicked.connect(_on_update_slicing_fragments)
main_widget.ui.reload_views_btn.clicked.connect(_on_reload_views)
main_widget.ui.extra_actions_btn.clicked.connect(_on_extra_actions)