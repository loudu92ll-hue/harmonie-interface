"""Dimensions et rendu des pièces jointes dans les bulles Harmonie."""
from pathlib import Path

import pygame

from harmonie_core.media import IMAGE_SUFFIXES


MAX_MEDIA_WIDTH = 320
MEDIA_HEIGHT = 180


def media_dimensions(attachment: dict, available_width: int) -> tuple:
    if not attachment:
        return 0, 0
    width = max(1, min(MAX_MEDIA_WIDTH, available_width))
    return width, MEDIA_HEIGHT if width >= 80 else max(40, width // 2)


def media_height(attachment: dict, available_width: int) -> int:
    if not attachment:
        return 0
    _, height = media_dimensions(attachment, available_width)
    return height + 10


def validate_image_preview(attachment: dict) -> dict:
    if not attachment or attachment.get("type") != "image":
        return {"valid": False, "error": "Pièce jointe image absente."}
    path = attachment.get("path")
    if not path or Path(path).suffix.casefold() not in IMAGE_SUFFIXES or not Path(path).is_file():
        return {"valid": False, "error": "Fichier image local introuvable."}
    try:
        image = pygame.image.load(str(path))
        return {"valid": True, "width": image.get_width(), "height": image.get_height()}
    except (pygame.error, OSError) as error:
        return {"valid": False, "error": str(error)}


def draw_media(surface: pygame.Surface, attachment: dict, x: int, y: int, theme, available_width: int) -> pygame.Rect:
    width, height = media_dimensions(attachment, available_width)
    rect = pygame.Rect(x, y, width, height)
    pygame.draw.rect(surface, theme.PANEL_SOLID if theme.name == "A" else theme.PANEL_RAISED, rect, border_radius=14)
    path = attachment.get("path")
    image_loaded = False
    if path and Path(path).suffix.casefold() in IMAGE_SUFFIXES and Path(path).is_file():
        try:
            image = pygame.image.load(str(path)).convert_alpha()
            scale = min(rect.width / image.get_width(), rect.height / image.get_height())
            size = (max(1, int(image.get_width() * scale)), max(1, int(image.get_height() * scale)))
            image = pygame.transform.smoothscale(image, size)
            frame = pygame.Surface(rect.size, pygame.SRCALPHA)
            frame.blit(image, image.get_rect(center=(rect.width // 2, rect.height // 2)))
            mask = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=14)
            frame.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(frame, rect)
            image_loaded = True
        except (pygame.error, OSError):
            image_loaded = False
    if not image_loaded:
        label = "VIDÉO" if attachment.get("type") == "video" else "IMAGE"
        font = pygame.font.Font(None, 24)
        text = font.render(label, True, theme.TEXT_DIM)
        surface.blit(text, text.get_rect(center=rect.center))
        if attachment.get("type") == "video":
            pygame.draw.polygon(surface, theme.ACCENT, [
                (rect.centerx - 8, rect.centery - 14),
                (rect.centerx - 8, rect.centery + 14),
                (rect.centerx + 12, rect.centery),
            ])
    pygame.draw.rect(surface, theme.BORDER_SOLID if theme.name == "A" else theme.BORDER, rect, 1, border_radius=14)
    return rect
