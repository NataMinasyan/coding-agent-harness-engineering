from wraplite.split import chunk_word


def wrap(text, width):
    """Greedy word wrap. Words longer than `width` are split into `width`-sized pieces."""
    lines = []
    current = ""
    for word in text.split():
        pieces = chunk_word(word, width) if len(word) > width else [word]
        for piece in pieces:
            if not current:
                current = piece
            elif len(current) + 1 + len(piece) <= width:
                current += " " + piece
            else:
                lines.append(current)
                current = piece
    if current:
        lines.append(current)
    return lines
