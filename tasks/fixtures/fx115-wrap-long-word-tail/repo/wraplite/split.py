def chunk_word(word, width):
    """Split a word that is longer than `width` into pieces of at most `width` characters."""
    return [word[i:i + width] for i in range(0, len(word) - 1, width)]
