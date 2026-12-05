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
import importlib
import os
import sys
from inspect import isclass

from PyUB.Types import Helper

__all__ = ["all_handlers"]

all_handlers = []
handlers_modules_dir_path = str(os.path.dirname(__file__))

sys.path.insert(0, Helper().plugin_dir_abspath())
sys.path.insert(1, handlers_modules_dir_path)

from core.hcore import DataHandlerBase

try:
    for entry in os.scandir(handlers_modules_dir_path):
        if entry.name.startswith("__"):
            continue

        if entry.name.endswith(".py"):
            import_name = entry.name[:-3]
        else:
            import_name = entry.name

        module = importlib.import_module(import_name)
        for name, attr in vars(module):
            if isclass(attr) and issubclass(attr, DataHandlerBase):
                all_handlers.append(attr)
except Exception as e:
    raise e
finally:
    sys.path.remove(Helper().plugin_dir_abspath())
    sys.path.remove(handlers_modules_dir_path)




