
from PyUB.Types.Properties import PropertyContainer, BoolProperty, ComboBoxProperty, FilePathProperty
from .core.manager.view import langconsts as lc


class Config(PropertyContainer):
    calculate_tokens = BoolProperty(default_value=True, name=lc.CALCULATE_TOKENS_NAME, tooltip=lc.CALCULATE_TOKENS_TOOLTIP)
    calculate_words = BoolProperty(default_value=True, name=lc.CALCULATE_WORDS_NAME, tooltip=lc.CALCULATE_WORDS_TOOLTIP)
    calculate_chars = BoolProperty(default_value=True, name=lc.CALCULATE_CHARS_NAME, tooltip=lc.CALCULATE_CHARS_TOOLTIP)
    archive_unpacking_place = ComboBoxProperty(
        items=(lc.UNPACK_PLACE_OPTION1, lc.UNPACK_PLACE_OPTION2),
        name=lc.UNPACK_PLACE_NAME,
        tooltip=lc.UNPACK_PLACE_TOOLTIP)
    unpacked_archives_folder = FilePathProperty(
        name=lc.UNPACKING_FOLDER_NAME,
        tooltip=lc.UNPACKING_FOLDER_TOOLTIP,
        placeholder = lc.SELECT_EXISTING_FOLDER,
        dialog_title = lc.SELECT_EXISTING_FOLDER)
