from typing import Optional

from PySide6.QtWidgets import QWidget

from PyUB.Types import Plugin
from PyUB.Types.Properties import PropertyContainer


class MyPlugin(Plugin):

    @classmethod
    def gui(cls) -> QWidget:
        from .core.manager.presenter import manager
        return manager.main_widget

    @classmethod
    def settings(cls) -> Optional[PropertyContainer]:
        from .config import Config
        return Config