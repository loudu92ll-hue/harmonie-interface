"""
Harmonie - Interface Principle Pygame v5
Mystical Fantasy RPG AI Assistant — Version COMPLÈTE
Toutes les fonctionnalités intégrées
"""
import pygame
import sys
import math
import time
import threading
import webbrowser
import re
import os
from ui.mystical_theme import Colors, Fonts, OrnateDrawer, Assets
from harmonie_connectors.ollama_client import generate, healthcheck, close as close_ollama
from harmonie_core.voice_modulator import HarmonieVoice
from harmonie_core.conversation_manager import ConversationManager
from harmonie_core.speech_to_text import SpeechToText
from harmonie_core.settings_manager import SettingsManager
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.code_generator import is_code_request, generate_code, save_code_to_file

# === CONFIGURATION ===
MIN_WIDTH = 800
MIN_HEIGHT = 600
FPS = 60

# === CLASSES D'ÉLÉMENTS UI ===

class Medallion:
    def __init__(self, center, radius, color, icon_text="", callback=None, gem_color="sapphire"):
        self.center = center
        self.radius = radius
        self.color = color
        self.icon_text = icon_text
        self.callback = callback
        self.gem_color = gem_color
        self.hovered = False
        self.font = Fonts.get_font(14, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_medallion_v3(surface, self.center, self.radius, self.color, 
                                       gem_color=self.gem_color, glow=True)
        if self.icon_text:
            text = self.font.render(self.icon_text, True, Colors.TEXT_PRIMARY)
            text_rect = text.get_rect(center=self.center)
            surface.blit(text, text_rect)
    
    def is_clicked(self, pos):
        dx = pos[0] - self.center[0]
        dy = pos[1] - self.center[1]
        return dx*dx + dy*dy <= self.radius*self.radius
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class FantasyButton:
    def __init__(self, rect, text, callback=None, with_feather=False):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.with_feather = with_feather
        self.hovered = False
        self.font = Fonts.get_font(12, bold=True)
    
    def draw(self, surface):
        OrnateDrawer.draw_fantasy_button_v3(surface, self.rect, self.text, self.font, 
                                            self.hovered, with_feather=self.with_feather)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)
    
    def update_hover(self, pos):
        self.hovered = self.is_clicked(pos)

class ChatBubble:
    def __init__(self, text, is_user=True, max_width=500, bubble_id=None):
        self.text = text
        self.is_user = is_user
        self.max_width = max_width
        self.bubble_id = bubble_id
        self.font = Fonts.get_font(13)
        self.avatar_radius = 18  # Réduit pour être proportionné au texte
        self.padding = 12
        self.links = self._extract_links(text)
        self.images = self._extract_images(text)
        self.link_rects = []  # Rectangles cliquables pour les liens
        self.calculate_size()
    
    def _extract_links(self, text):
        return re.findall(r'https?://\S+', text)
    
    def _extract_images(self, text):
        # Détecter les URLs d'images
        urls = re.findall(r'https?://\S+\.(jpg|jpeg|png|gif|webp)', text, re.IGNORECASE)
        return urls
    
    def calculate_size(self):
        words = self.text.split(' ')
        lines = []
        current_line = []
        
        for word in words:
            test_line = ' '.join(current_line + [word])
            test_width = self.font.size(test_line)[0]
            if test_width > self.max_width - 2*self.padding:
                if current_line:
                    lines.append(' '.join(current_line))
                    current_line = [word]
                else:
                    lines.append(word)
            else:
                current_line.append(word)
        if current_line:
            lines.append(' '.join(current_line))
        
        self.lines = lines
        self.line_height = self.font.get_height() + 3
        self.text_height = len(lines) * self.line_height
        self.links_height = len(self.links) * 16 if self.links else 0
        self.width = min(self.max_width, max(self.font.size(line)[0] for line in lines) + 2*self.padding)
        self.height = self.text_height + 2*self.padding + self.links_height
    
    def draw(self, surface, x, y):
        self.link_rects = []
        
        if self.is_user:
            bubble_x = x - self.width
            avatar_x = x - self.width - self.avatar_radius*2 - 12
        else:
            bubble_x = x + self.avatar_radius*2 + 12
            avatar_x = x
        
        bubble_rect = pygame.Rect(bubble_x, y, self.width, self.height)
        
        # Avatar
        avatar_center = (avatar_x + self.avatar_radius, y + self.avatar_radius)
        avatar_color = Colors.AVATAR_USER if self.is_user else Colors.AVATAR_HARMONIE
        gem_color = "sapphire" if self.is_user else "amethyst"
        OrnateDrawer.draw_medallion_v3(surface, avatar_center, self.avatar_radius, avatar_color, 
                                       gem_color=gem_color, glow=True)
        
        # Icône avatar
        icon_font = Fonts.get_font(12, bold=True)
        icon_char = "U" if self.is_user else "H"
        icon_surface = icon_font.render(icon_char, True, Colors.TEXT_PRIMARY)
        icon_rect = icon_surface.get_rect(center=avatar_center)
        surface.blit(icon_surface, icon_rect)
        
        # Bulle
        OrnateDrawer.draw_chat_bubble_v3(surface, bubble_rect, self.is_user, self.lines, self.font, self.padding)
        
        # Liens cliquables
        if self.links:
            link_y = y + self.padding + self.text_height + 4
            link_font = Fonts.get_font(10)
            for i, link in enumerate(self.links):
                link_text = f"🔗 {link[:30]}{'...' if len(link) > 30 else ''}"
                link_surface = link_font.render(link_text, True, Colors.CRYSTAL_BLUE)
                link_rect = link_surface.get_rect(topleft=(bubble_x + self.padding, link_y + i*16))
                surface.blit(link_surface, link_rect)
                self.link_rects.append((link_rect, link))
        
        return self.height
    
    def check_link_click(self, pos):
        """Vérifie si un clic est sur un lien"""
        for rect, link in self.link_rects:
            if rect.collidepoint(pos):
                return link
        return None

# === FENÊTRE PRINCIPALE ===
class HarmonieApp:
    def __init__(self):
        pygame.init()
        
        # Charger les paramètres
        self.settings = SettingsManager()
        
        # Taille de fenêtre fixe au démarrage + centrage
        w, h = 1000, 700  # Taille par défaut
        
        # Centrer la fenêtre sur l'écran (via variable d'environnement SDL)
        import os
        info_temp = pygame.display.Info()
        screen_w, screen_h = info_temp.current_w, info_temp.current_h
        x = (screen_w - w) // 2
        y = (screen_h - h) // 2
        os.environ['SDL_VIDEO_WINDOW_POS'] = f"{x},{y}"
        
        self.gem_theme = self.settings.get("gem_theme", "amethyst")
        self.nebula_theme = self.settings.get("nebula_theme", "violet")
        
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        pygame.display.set_caption("Harmonie - Mystical Fantasy AI Assistant")
        self.clock = pygame.time.Clock()
        self.running = True
        self.time_offset = 0
        
        # Composants
        self.voice = HarmonieVoice()
        self.voice.set_profile(self.settings.get("voice_profile", "chaleureuse"))
        self.conv_mgr = ConversationManager()
        self.stt = SpeechToText()
        self.reasoning = ReasoningEngine()  # Moteur de raisonnement avancé
        
        # État
        self.messages = []
        self.input_text = ""
        self.input_active = False
        self.mic_active = False
        self.is_recording = False
        self.ollama_status = healthcheck()
        self.current_panel = None  # Panel actuel (journal, sortilèges, etc.)
        
        self._load_history()
        self.layout()
    
    def _load_history(self):
        history = self.conv_mgr.get_messages(limit=10)
        for i, msg in enumerate(history):
            is_user = msg["role"] == "user"
            self.messages.append(ChatBubble(msg["content"], is_user=is_user, bubble_id=i))
        if not self.messages:
            welcome = "Bonjour ! Je suis Harmonie, votre assistante IA mystique. Comment puis-je vous aider ?"
            self.messages.append(ChatBubble(welcome, is_user=False, bubble_id=0))
            self.conv_mgr.add_message("assistant", welcome)
    
    def layout(self):
        w, h = self.screen.get_size()
        
        # Header
        self.header_rect = pygame.Rect(15, 15, w - 30, 70)
        self.logo_medallion = Medallion(
            center=(55, 50), radius=20,
            color=Colors.CRYSTAL_BLUE, icon_text="H", gem_color="sapphire"
        )
        
        # Barres de ressources
        bar_width = min(160, w // 5)
        self.mana_bar_rect = pygame.Rect(w - bar_width - 15, 25, bar_width, 20)
        self.energy_bar_rect = pygame.Rect(w - bar_width - 15, 50, bar_width, 20)
        self.mana_value = 75
        self.energy_value = 90
        
        # Sidebar
        sidebar_width = max(130, w // 6)
        self.sidebar_rect = pygame.Rect(15, 95, sidebar_width, h - 210)
        btn_height = 32
        btn_spacing = 5
        self.buttons = [
            FantasyButton(pygame.Rect(22, 108, sidebar_width - 16, btn_height), "Journal", 
                          callback=lambda: self.open_panel("journal")),
            FantasyButton(pygame.Rect(22, 108 + btn_height + btn_spacing, sidebar_width - 16, btn_height), "Sortilèges",
                          callback=lambda: self.open_panel("sortileges")),
            FantasyButton(pygame.Rect(22, 108 + 2*(btn_height + btn_spacing), sidebar_width - 16, btn_height), "Lexique",
                          callback=lambda: self.open_panel("lexique")),
            FantasyButton(pygame.Rect(22, 108 + 3*(btn_height + btn_spacing), sidebar_width - 16, btn_height), "Params",
                          callback=lambda: self.open_panel("params")),
        ]
        
        # Zone de chat
        chat_x = sidebar_width + 22
        chat_width = w - chat_x - 12
        chat_height = h - 210
        self.chat_rect = pygame.Rect(chat_x, 95, chat_width, chat_height)
        
        # Zone de saisie
        input_y = h - 100
        mic_size = 32
        send_width = 70
        self.input_rect = pygame.Rect(chat_x, input_y, chat_width - mic_size - send_width - 20, 38)
        self.send_button = FantasyButton(
            pygame.Rect(w - send_width - 15, input_y, send_width, 38),
            "Envoyer", callback=self.send_message, with_feather=True
        )
        self.mic_medallion = Medallion(
            center=(w - send_width - 15 - mic_size//2 - 6, input_y + 19),
            radius=mic_size//2,
            color=Colors.ENERGY_BAR if self.mic_active else Colors.TEXT_SECONDARY,
            icon_text="MIC" if not self.is_recording else "STOP",
            callback=self.toggle_mic,
            gem_color="sapphire"
        )
        
        # Barre de statut
        self.status_rect = pygame.Rect(15, h - 50, w - 30, 35)
    
    def open_panel(self, panel_name: str):
        """Ouvre un panel (journal, sortilèges, etc.)"""
        self.current_panel = panel_name
        if panel_name == "journal":
            self.voice.speak("Ouverture du Journal de Quêtes. Voici vos conversations précédentes.", add_personality=False)
        elif panel_name == "sortileges":
            self.voice.speak("Ouverture des Sortilèges. Vous pouvez changer le profil de voix.", add_personality=False)
            # Changer de profil de voix
            profiles = ["chaleureuse", "mystique", "dynamique", "douce"]
            current = self.settings.get("voice_profile", "chaleureuse")
            idx = profiles.index(current) if current in profiles else 0
            next_profile = profiles[(idx + 1) % len(profiles)]
            self.voice.set_profile(next_profile)
            self.settings.set("voice_profile", next_profile)
        elif panel_name == "lexique":
            self.voice.speak("Ouverture du Lexique. Voici les termes magiques que je connais.", add_personality=False)
        elif panel_name == "params":
            self.voice.speak("Ouverture des Paramètres.", add_personality=False)
            # Changer de thème
            self.gem_theme = "sapphire" if self.gem_theme == "amethyst" else "amethyst"
            self.nebula_theme = "blue" if self.nebula_theme == "violet" else "violet"
            self.settings.set("gem_theme", self.gem_theme)
            self.settings.set("nebula_theme", self.nebula_theme)
    
    def toggle_mic(self):
        """Active/désactive la reconnaissance vocale"""
        if self.is_recording:
            # Arrêter l'enregistrement
            self.is_recording = False
            self.mic_active = False
            self.mic_medallion.color = Colors.TEXT_SECONDARY
            self.mic_medallion.icon_text = "MIC"
            
            # Transcrire dans un thread
            threading.Thread(target=self._process_recording, daemon=True).start()
        else:
            # Démarrer l'enregistrement
            self.is_recording = True
            self.mic_active = True
            self.mic_medallion.color = Colors.ENERGY_BAR
            self.mic_medallion.icon_text = "STOP"
            self.stt.start_recording()
            self.voice.speak("Je vous écoute... Parlez maintenant.", add_personality=False)
            
            # Arrêt automatique après 10 secondes
            threading.Timer(10.0, self._auto_stop_recording).start()
    
    def _auto_stop_recording(self):
        """Arrête automatiquement l'enregistrement après un timeout"""
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            self.mic_medallion.color = Colors.TEXT_SECONDARY
            self.mic_medallion.icon_text = "MIC"
            self.voice.speak("Fin de l'enregistrement.", add_personality=False)
            threading.Thread(target=self._process_recording, daemon=True).start()
    
    def _process_recording(self):
        """Traite l'enregistrement audio dans un thread"""
        audio_data = self.stt.stop_recording()
        if audio_data:
            text = self.stt.transcribe(audio_data)
            if text:
                # Envoyer le texte transcrit
                self.input_text = text
                self.send_message()
            else:
                self.voice.speak("Je n'ai pas bien entendu. Pouvez-vous répéter ?", add_personality=False)
        else:
            self.voice.speak("Aucun son détecté.", add_personality=False)
    
    def send_message(self):
        if not self.input_text.strip():
            return
        
        user_text = self.input_text
        self.input_text = ""
        self.input_active = False
        
        user_bubble = ChatBubble(user_text, is_user=True, bubble_id=len(self.messages))
        self.messages.append(user_bubble)
        self.conv_mgr.add_message("user", user_text)
        
        threading.Thread(target=self._ask_ollama, args=(user_text,), daemon=True).start()
    
    def _ask_ollama(self, user_text: str):
        # Bubble de réflexion avec ID unique
        thinking_id = f"thinking_{time.time()}_{id(user_text)}"
        thinking_bubble = ChatBubble("Je réfléchis...", is_user=False, bubble_id=thinking_id)
        self.messages.append(thinking_bubble)
        
        try:
            # Détecter si c'est une demande de code
            if is_code_request(user_text):
                # Générer du code
                result = generate_code(user_text)
                if result["status"] == "ok":
                    code = result["code"]
                    # Sauvegarder le code
                    filename = f"code_{int(time.time())}.py"
                    file_path = save_code_to_file(code, filename)
                    reply = f"✅ Code généré et sauvegardé dans :\n{file_path}\n\n```python\n{code[:500]}{'...' if len(code) > 500 else ''}\n```"
                else:
                    reply = f"Erreur génération code : {result.get('error', 'inconnue')}"
            else:
                # Requête normale avec reasoning engine
                enhanced_prompt = self.reasoning.get_enhanced_prompt(user_text)
                result = generate(enhanced_prompt)
                if result["status"] == "ok":
                    reply = result["response"]
                else:
                    reply = f"Erreur : {result.get('error', 'inconnue')}"
        except Exception as e:
            reply = f"Erreur de connexion : {str(e)}"
        
        # Supprimer la bubble de réflexion par ID
        self.messages = [m for m in self.messages if m.bubble_id != thinking_id]
        
        response_bubble = ChatBubble(reply, is_user=False, bubble_id=f"response_{time.time()}")
        self.messages.append(response_bubble)
        self.conv_mgr.add_message("assistant", reply, {})
        
        # Sauvegarder la taille de fenêtre
        w, h = self.screen.get_size()
        self.settings.set("window_width", w)
        self.settings.set("window_height", h)
        
        self.voice.speak(reply[:200], add_personality=True)  # Limiter la voix au début
    
    def draw_header(self):
        OrnateDrawer.draw_shadow(self.screen, self.header_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.header_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.header_rect, gem_color=self.gem_theme)
        
        # Titre
        title_font = Fonts.get_font(24, bold=True)
        title_text = title_font.render("HARMONIE", True, Colors.TEXT_GOLD)
        title_shadow = title_font.render("HARMONIE", True, (0, 0, 0))
        title_rect = title_text.get_rect(midleft=(85, 35))
        self.screen.blit(title_shadow, title_rect.move(2, 2))
        self.screen.blit(title_text, title_rect)
        
        # Sous-titre
        subtitle_font = Fonts.get_font(10)
        subtitle_text = subtitle_font.render("Mystical Fantasy AI Assistant", True, Colors.TEXT_SECONDARY)
        subtitle_rect = subtitle_text.get_rect(midleft=(85, 58))
        self.screen.blit(subtitle_text, subtitle_rect)
        
        self.logo_medallion.draw(self.screen)
        
        # Barres
        OrnateDrawer.draw_resource_bar_v3(
            self.screen, self.mana_bar_rect, self.mana_value, 100,
            Colors.MANA_BAR, Colors.MANA_BAR_LIGHT, Colors.MANA_BAR_BG, f"Mana: {self.mana_value}"
        )
        OrnateDrawer.draw_resource_bar_v3(
            self.screen, self.energy_bar_rect, self.energy_value, 100,
            Colors.ENERGY_BAR, Colors.ENERGY_BAR_LIGHT, Colors.ENERGY_BAR_BG, f"Énergie: {self.energy_value}"
        )
    
    def draw_sidebar(self):
        OrnateDrawer.draw_shadow(self.screen, self.sidebar_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.sidebar_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.sidebar_rect, gem_color=self.gem_theme)
        
        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons:
            button.update_hover(mouse_pos)
            button.draw(self.screen)
    
    def draw_chat(self):
        OrnateDrawer.draw_shadow(self.screen, self.chat_rect, offset=4, alpha=100, border_radius=15)
        OrnateDrawer.draw_gradient_rect(self.screen, self.chat_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=15)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.chat_rect, gem_color=self.gem_theme)
        
        y_offset = self.chat_rect.y + 15
        x_start = self.chat_rect.x + 45
        x_end = self.chat_rect.right - 45
        max_y = self.chat_rect.bottom - 15
        
        for msg in self.messages[-8:]:
            if y_offset > max_y - 80:
                break
            height = msg.draw(self.screen, x_start if not msg.is_user else x_end, y_offset)
            y_offset += height + 15
    
    def draw_input(self):
        input_bg = Colors.BUTTON_ACTIVE if self.input_active else Colors.BUTTON_BG
        OrnateDrawer.draw_shadow(self.screen, self.input_rect, offset=3, alpha=80, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.input_rect, 
                                        input_bg, Colors.BUTTON_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.input_rect, gem_color=self.gem_theme)
        
        label_font = Fonts.get_font(12)
        if self.input_text:
            text_surface = label_font.render(self.input_text, True, Colors.TEXT_PRIMARY)
            self.screen.blit(text_surface, (self.input_rect.x + 10, self.input_rect.centery - 7))
        elif not self.input_active:
            placeholder = label_font.render("Écrivez ou parlez...", True, Colors.TEXT_SECONDARY)
            self.screen.blit(placeholder, (self.input_rect.x + 10, self.input_rect.centery - 7))
        
        if self.input_active and int(time.time() * 2) % 2 == 0:
            if self.input_text:
                text_width = label_font.size(self.input_text)[0]
                cursor_x = self.input_rect.x + 10 + text_width
            else:
                cursor_x = self.input_rect.x + 10
            pygame.draw.line(self.screen, Colors.TEXT_GOLD, 
                           (cursor_x, self.input_rect.y + 6), 
                           (cursor_x, self.input_rect.bottom - 6), 2)
        
        self.send_button.update_hover(pygame.mouse.get_pos())
        self.send_button.draw(self.screen)
        self.mic_medallion.draw(self.screen)
    
    def draw_status_bar(self):
        OrnateDrawer.draw_shadow(self.screen, self.status_rect, offset=2, alpha=60, border_radius=10)
        OrnateDrawer.draw_gradient_rect(self.screen, self.status_rect, 
                                        Colors.PANEL_BG_LIGHT, Colors.PANEL_BG, "vertical", border_radius=10)
        OrnateDrawer.draw_ornate_border_v3(self.screen, self.status_rect, gem_color=self.gem_theme)
        
        ollama_text = "Ollama: OK" if self.ollama_status.get("status") == "ok" else "Ollama: ERREUR"
        mic_text = "🎤 ENREGISTREMENT" if self.is_recording else "Micro: off"
        status_text = f"Harmonie | {ollama_text} | {mic_text} | {len(self.messages)} msgs"
        label_font = Fonts.get_font(10)
        text_surface = label_font.render(status_text, True, Colors.TEXT_GLOW)
        self.screen.blit(text_surface, (self.status_rect.x + 10, self.status_rect.centery - 6))
    
    def handle_input(self, event):
        if event.type == pygame.VIDEORESIZE:
            new_w = max(MIN_WIDTH, event.w)
            new_h = max(MIN_HEIGHT, event.h)
            self.screen = pygame.display.set_mode((new_w, new_h), pygame.RESIZABLE)
            self.layout()
            self.settings.set("window_width", new_w)
            self.settings.set("window_height", new_h)
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            # Boutons sidebar
            for button in self.buttons:
                if button.is_clicked(pos) and button.callback:
                    button.callback()
            
            # Bouton envoyer
            if self.send_button.is_clicked(pos):
                self.send_message()
            
            # Micro
            if self.mic_medallion.is_clicked(pos):
                self.toggle_mic()
            
            # Liens dans les bulles
            for msg in self.messages:
                link = msg.check_link_click(pos)
                if link:
                    webbrowser.open(link)
                    self.voice.speak("Ouverture du lien dans votre navigateur.", add_personality=False)
                    break
            
            # Zone de saisie
            if self.input_rect.collidepoint(pos):
                self.input_active = True
            else:
                self.input_active = False
        
        elif event.type == pygame.KEYDOWN and self.input_active:
            if event.key == pygame.K_RETURN:
                self.send_message()
            elif event.key == pygame.K_BACKSPACE:
                self.input_text = self.input_text[:-1]
            elif event.key == pygame.K_ESCAPE:
                self.input_active = False
            elif event.unicode.isprintable():
                self.input_text += event.unicode
    
    def run(self):
        while self.running:
            self.time_offset += 0.016
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                self.handle_input(event)
            
            if int(self.time_offset) % 30 == 0:
                self.ollama_status = healthcheck()
            
            w, h = self.screen.get_size()
            OrnateDrawer.draw_starry_background_v3(self.screen, w, h, self.time_offset, 
                                                   nebula_color=self.nebula_theme)
            self.draw_header()
            self.draw_sidebar()
            self.draw_chat()
            self.draw_input()
            self.draw_status_bar()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        self.stt.cleanup()
        close_ollama()
        pygame.quit()
        sys.exit()

# === POINT D'ENTRÉE ===
if __name__ == "__main__":
    app = HarmonieApp()
    app.run()
