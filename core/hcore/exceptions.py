__all__ = ["WrongDataVersion", "LoadingError", "ChatNotLoaded"]


class WrongDataVersion(Exception):
    """Raised if the data is recognized but version is not supported."""

    def __init__(self, curr_ver: str, req_ver: str, *args):
        """
        Initializer for the WrongDataVersion class

        Args:
            curr_ver (str): The current version
            req_ver (str): The required version
        """
        super().__init__(args)
        self._current_version = curr_ver
        self._required_version = req_ver

    def current_version(self) -> str:
        return self._current_version

    def required_version(self) -> str:
        return self._required_version

    def __str__(self):
        return f"Wrong data version! Current version: {self._current_version}. Required version: {self._required_version}"


class LoadingError(Exception):
    """Raised when an error occurs during data loading."""
    pass


class ChatNotLoaded(Exception):
    """Raised when accessing a chat that has not been loaded yet."""
    pass