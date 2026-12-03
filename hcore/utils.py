import re


def word_count(text: str) -> int:
    """
    Returns the number of words in a given string

    Args:
        text (str): The source text to be evaluated

    Returns:
        int: The number of words in a given text
    """
    text = re.sub(r'[^\w\s]', '', text.lower())
    return len([word for word in text.split() if word])