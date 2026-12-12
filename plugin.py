import sys
from functools import wraps
from typing import Optional, Callable

from PySide6.QtWidgets import QWidget

from PyUB.Types import Plugin, Helper
from PyUB.Types.Properties import PropertyContainer


class MyPlugin(Plugin):

    @staticmethod
    def insert_root_path(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(cls, *args, **kwargs):
            try:
                sys.path.insert(0, Helper().plugin_dir_abspath())
                result = func(cls, *args, **kwargs)
            except Exception as e:
                raise
            finally:
                sys.path.remove(Helper().plugin_dir_abspath())
                print("finally сработал")
            return result

        return wrapper



    @classmethod
    @insert_root_path
    def gui(cls) -> QWidget:
        from core.manager.presenter import manager
        return manager.main_widget

    @classmethod
    @insert_root_path
    def settings(cls) -> Optional[PropertyContainer]:
        from config import Config
        return Config