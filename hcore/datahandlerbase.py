from abc import ABCMeta, abstractmethod
from typing import Optional

from .types import ChatInfo, DataStats, ChatStats, Message

class DataHandlerBase(metaclass=ABCMeta):
    """Loader and processor of conversation data.

    Loads data from the specified folder, provides statistics about the
    imported data, a list of chats, and access to messages of the selected
    chat and their threads.

    Attributes:
        provider_name(str): name of the LLM data provider, for example, Deepseek
    """
    
    provider_name = "Unnamed DataHandler"

    @abstractmethod
    def __init__(self, data_path: str) -> None:
        """
        Initializes the instance and loads data from the given folder.

        Args:
            data_path: path to the folder containing the data

        Raises:
            WrongDataVersion: If the data is recognized but version is not supported
            LoadingError: If the handler cannot process input data
        """
        raise NotImplementedError

    @abstractmethod
    def get_data_stats(self) -> DataStats:
        """
        Returns information about the imported data.

        Returns:
            DataStats: statistics about the imported data
        """
        raise NotImplementedError

    @abstractmethod
    def get_chat_list(self) -> list[ChatInfo]:
        """
        Returns the list of chats.

        Returns:
            list[ChatInfo]: a list of objects with chat information
        """
        raise NotImplementedError

    @abstractmethod
    def load_chat(self, index: int) -> ChatStats:
        """
        Loads the chat at the specified index.

        Args:
            index: index of the chat in the list of chats (zero-based),
                must be within the range [0, len(get_chats()) - 1]

        Returns:
            ChatStats: statistics of the loaded chat

        Raises:
            IndexError: If the index is out of the valid range
            LoadingError: If error occurs while loading the chat
        """
        raise NotImplementedError

    @abstractmethod
    def get_chat_stats(self) -> ChatStats:
        """
        Returns the statistics of the currently loaded chat.

        Returns:
            ChatStats: statistics of the loaded chat

        Raises:
            ChatNotLoaded: If no chat has been loaded yet
        """
        raise NotImplementedError

    @abstractmethod
    def get_loaded_chat_index(self) -> int:
        """
        Returns the index of the currently loaded chat.

        Returns:
            int: index of the loaded chat (zero-based)

        Raises:
            ChatNotLoaded: If no chat has been loaded yet
        """
        raise NotImplementedError

    @abstractmethod
    def get_message(self, msg_index: int) -> Message:
        """
        Returns the message at the specified index.

        Args:
            msg_index: index of the message in the loaded chat (zero-based),
                must be within the range [0, number_of_messages - 1]

        Returns:
            Message: the message object containing sender, text,
                timestamp, and other message details

        Raises:
            ChatNotLoaded: If no chat has been loaded yet
            IndexError: If the index is out of the valid range
        """
        raise NotImplementedError

    @abstractmethod
    def extract_message_thread(self, msg_index: int) -> list[Message]:
        """
        Returns the list of messages in the thread ending with the message at specified index.

        Args:
            msg_index: index of the last message in the thread

        Returns:
            list[Message]: a list of messages in the thread, ordered from
                the root message to the specified terminating message

        Raises:
            ChatNotLoaded: If no chat has been loaded yet
            IndexError: If the index is out of the valid range
        """
        raise NotImplementedError

    @abstractmethod
    def get_message_thread(self) -> Optional[list[Message]]:
        """
        Returns the list of messages in the thread extracted earlier.

        Returns:
            list[Message]: a list of messages in the thread, ordered from
                the root message to the specified terminating message
            None: If thread of message is not extracted
        """
        raise NotImplementedError

    def prepare_remove(self):
        """
        Performs preparation for handler removal.
        """
        pass