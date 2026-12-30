"""Calcul pur des dimensions de la zone de saisie Harmonie."""

SIDE_MARGIN = 15
CONTROL_HEIGHT = 48
CONTROL_GAP = 10
MIC_SIZE = 48
ENTER_WIDTH = 120
SEND_WIDTH = 72
STATUS_HEIGHT = 20


def input_layout(width: int, height: int) -> dict:
    """Retourne les rectangles de la barre de saisie et de la barre de statut."""
    y = height - 86
    send_x = width - SIDE_MARGIN - SEND_WIDTH
    enter_x = send_x - CONTROL_GAP - ENTER_WIDTH
    mic_x = enter_x - CONTROL_GAP - MIC_SIZE
    input_width = mic_x - CONTROL_GAP - SIDE_MARGIN

    return {
        "input": (SIDE_MARGIN, y, input_width, CONTROL_HEIGHT),
        "mic": (mic_x, y, MIC_SIZE, CONTROL_HEIGHT),
        "enter": (enter_x, y, ENTER_WIDTH, CONTROL_HEIGHT),
        "send": (send_x, y, SEND_WIDTH, CONTROL_HEIGHT),
        "status": (SIDE_MARGIN, height - 28, width - 2 * SIDE_MARGIN, STATUS_HEIGHT),
    }
