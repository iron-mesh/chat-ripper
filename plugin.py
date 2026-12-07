import sys
from typing import Optional

from PySide6.QtWidgets import QWidget

from PyUB.Types import Plugin, Helper
from PyUB.Types.Properties import PropertyContainer


class MyPlugin(Plugin):

    @classmethod
    def gui(cls) -> QWidget:
        sys.path.insert(0, Helper().plugin_dir_abspath())
        from core.manager.presenter import manager
        sys.path.remove(Helper().plugin_dir_abspath())
        return manager.main_widget

    @classmethod
    def settings(cls) -> Optional[PropertyContainer]:
        from config import Config
        return Config