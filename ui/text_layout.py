"""Calcul partagé du texte dans les bulles Harmonie."""


def wrap_text(text: str, font, max_width: int) -> list:
    words = text.split(" ")
    lines = []
    current = []
    for word in words:
        candidate = " ".join(current + [word])
        if font.size(candidate)[0] > max_width:
            if current:
                lines.append(" ".join(current))
                current = [word]
            else:
                lines.append(word)
        else:
            current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines


def message_text_height(text: str, font, max_width: int) -> int:
    lines = wrap_text(text, font, max_width)
    return len(lines) * (font.get_height() + 2) + 24 + 15
