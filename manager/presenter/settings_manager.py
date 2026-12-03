import json
import os

from PyUB.Types import Helper
from PySide6.QtCore import QSettings
from ..view.main_widget import MainWidget
from .. import manager_config as mconfig

__all__ = ["settings"]

if  MainWidget.instance():
    _main_widget = MainWidget.instance()
else:
    _main_widget = MainWidget()

_helper = Helper()

_path = os.path.join(_helper.plugin_localstorage_dir_abspath(), "config")
settings = QSettings(str(_path), QSettings.Format.IniFormat)

def _save_settings():
    settings.setValue("splitter_sizes", _main_widget.ui.splitter.sizes())
    settings.setValue("msgs_per_fragment", _main_widget.ui.fragment_length_spinBox.value())
    settings.setValue("recents", json.dumps(_main_widget.recent_list_model.stringList()[:mconfig.recents_list_length]))
    settings.sync()

def _apply_settings():
    _main_widget.ui.splitter.setSizes(
        [int(i) for i in settings.value("splitter_sizes")]
    )
    _main_widget.ui.fragment_length_spinBox.setValue(settings.value("msgs_per_fragment", type=int))

    path_list = json.loads(settings.value("recents", "[]", type=str))
    _main_widget.recent_list_model.setStringList([p for p in path_list if os.path.exists(p)])

_helper.app_closing.connect(_save_settings)
_helper.plugin_deactivating.connect(_save_settings)

if not settings.childKeys():
    _save_settings()
else:
    _apply_settings()