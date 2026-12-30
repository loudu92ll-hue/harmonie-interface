"""
Harmonie - Application
Thème A : Verre Dépoli | Thème B : Carbone Mat & Néon
Icônes professionnelles PNG | Raisonnement MIT/Oxford
"""
import pygame
import sys
import math
import time
import threading
import webbrowser
import re
import os
import platform
from ui.mystical_theme import Fonts, Draw, ThemeA, ThemeB
from ui.icons import load_all_icons
from harmonie_connectors.ollama_client import generate, generate_complex, healthcheck, close as close_ollama
from harmonie_core.voice_modulator import HarmonieVoice
from harmonie_core.conversation_manager import ConversationManager
from harmonie_core.speech_to_text import SpeechToText
from harmonie_core.settings_manager import SettingsManager
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.math_engine import MathEngine
from harmonie_core.logic_engine import LogicEngine
from harmonie_core.environment_engine import EnvironmentEngine
from harmonie_core.translation_engine import TranslationEngine
from harmonie_core.code_generator import is_code_request, generate_code, save_code_to_file

MIN_W, MIN_H = 800, 600
FPS = 60

# === BOUTON ===

class Btn:
    def __init__(self, rect, text, callback=None, primary=False, icon=None):
        self.rect = rect
        self.text = text
        self.callback = callback
        self.primary = primary
        self.icon = icon
    
    def draw(self, surface, theme, icon_surfaces=None):
        Draw.button(surface, self.rect, self.text, theme, self.primary, self.icon, icon_surfaces)
    
    def clicked(self, pos):
        return self.rect.collidepoint(pos)

# === SIDEBAR ITEM ===

class SideItem:
    def __init__(self, rect, icon_name, label, callback=None):
        self.rect = rect
        self.icon_name = icon_name
        self.label = label
        self.callback = callback
    
    def draw(self, surface, theme, active=False, icon_surfaces=None):
        icon_size = 36
        icon_rect = pygame.Rect(
            self.rect.x + (self.rect.width - icon_size) // 2,
            self.rect.y + 8,
            icon_size, icon_size
        )
        
        # Fond circulaire pour l'icône
        if theme.name == "A":
            pygame.draw.circle(surface, (40, 44, 58), icon_rect.center, icon_size // 2 + 4)
            pygame.draw.circle(surface, theme.BORDER_SOLID, icon_rect.center, icon_size // 2 + 4, 1)
        else:
            pygame.draw.circle(surface, theme.PANEL_RAISED, icon_rect.center, icon_size // 2 + 4)
            pygame.draw.circle(surface, theme.BORDER, icon_rect.center, icon_size // 2 + 4, 1)
        
        # Icône
        if icon_surfaces and self.icon_name in icon_surfaces:
            icon_surf = icon_surfaces[self.icon_name]
            if icon_surf.get_width() != icon_size:
                icon_surf = pygame.transform.smoothscale(icon_surf, (icon_size, icon_size))
            # Recolorer si actif
            if active:
                icon_surf = self._recolor(icon_surf, theme.ACCENT)
            surface.blit(icon_surf, icon_surf.get_rect(center=icon_rect.center))
        else:
            fallback = {"user": "A", "history": "H", "settings": "P", "system": "S"}.get(self.icon_name, "?")
            f = Fonts.get(16, bold=True)
            s = f.render(fallback, True, theme.ACCENT if active else theme.TEXT_DIM)
            surface.blit(s, s.get_rect(center=icon_rect.center))
        
        # Label
        label_font = Fonts.get(11)
        label_color = theme.ACCENT if active else theme.TEXT_DIM
        label_surf = label_font.render(self.label, True, label_color)
        surface.blit(label_surf, label_surf.get_rect(midtop=(self.rect.centerx, self.rect.y + icon_size + 16)))
    
    def _recolor(self, surf, color):
        """Recolorie une icône en gardant la transparence"""
        recolored = surf.copy()
        recolored.fill(color, special_flags=pygame.BLEND_RGBA_MULT)
        return recolored
    
    def clicked(self, pos):
        return self.rect.collidepoint(pos)

# === MESSAGE ===

class Msg:
    def __init__(self, text, is_user=True, msg_id=None):
        self.text = text
        self.is_user = is_user
        self.msg_id = msg_id
        self.font = Fonts.get(15)
        self.links = re.findall(r'https?://\S+', text)
        self.link_rects = []
    
    def draw(self, surface, x, y, theme, max_w=500, icon_surfaces=None):
        self.link_rects = []
        h = Draw.message(surface, x, y, self.text, self.is_user, theme, self.font, max_w, icon_surfaces)
        
        if self.links:
            lf = Fonts.get(11)
            ly = y + h - 10
            for i, link in enumerate(self.links):
                lt = f"🔗 {link[:25]}{'...' if len(link) > 25 else ''}"
                ls = lf.render(lt, True, theme.ACCENT)
                lr = ls.get_rect(topleft=(x + 45, ly + i * 14))
                surface.blit(ls, lr)
                self.link_rects.append((lr, link))
        
        return h
    
    def check_link(self, pos):
        for r, link in self.link_rects:
            if r.collidepoint(pos):
                return link
        return None

# === APPLICATION ===

class HarmonieApp:
    def __init__(self):
        pygame.init()
        
        self.settings = SettingsManager()
        self.theme_name = self.settings.get("theme", "A")
        self.theme = Draw.get_theme(self.theme_name)
        
        # Taille + centrage
        w, h = 1000, 700
        info = pygame.display.Info()
        x = (info.current_w - w) // 2
        y = (info.current_h - h) // 2
        os.environ['SDL_VIDEO_WINDOW_POS'] = f"{x},{y}"
        
        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        pygame.display.set_caption("Harmonie - Assistant IA")
        self.clock = pygame.time.Clock()
        self.running = True
        self.t = 0
        
        # Composants
        self.voice = HarmonieVoice()
        self.voice.set_profile(self.settings.get("voice_profile", "chaleureuse"))
        self.conv = ConversationManager()
        self.stt = SpeechToText()
        self.reasoning = ReasoningEngine()
        self.math_engine = MathEngine()
        self.logic_engine = LogicEngine()
        self.environment_engine = EnvironmentEngine()
        self.translation_engine = TranslationEngine()
        
        # Icônes PNG professionnelles
        self.icons = load_all_icons(size=64)
        self.icon_surfaces = {}
        for name, img in self.icons.items():
            self.icon_surfaces[name] = pygame.image.fromstring(img.tobytes(), img.size, img.mode)
        
        # État
        self.messages = []
        self.input_text = ""
        self.input_active = False
        self.mic_active = False
        self.is_recording = False
        self.ollama_ok = healthcheck().get("status") == "ok"
        self.active_side = "agents"
        self.scroll_offset = 0
        self.auto_scroll = True
        
        self._load_history()
        self.layout()
    
    def _load_history(self):
        welcome = "Bonjour ! Comment puis-je vous aider aujourd'hui ?"
        self.messages.append(Msg(welcome, is_user=False, msg_id=0))
        self.conv.add_message("assistant", welcome)
    
    def layout(self):
        w, h = self.screen.get_size()
        
        self.header = pygame.Rect(15, 15, w - 30, 60)
        
        sw = 90
        chat_top = 85
        chat_bottom = h - 105
        self.sidebar = pygame.Rect(15, chat_top, sw, chat_bottom - chat_top)
        ih, isp = 70, 5
        self.side_items = [
            SideItem(pygame.Rect(20, 90, sw-10, ih), "user", "Agents", lambda: self.set_side("agents")),
            SideItem(pygame.Rect(20, 90+ih+isp, sw-10, ih), "history", "Historique", lambda: self.set_side("historique")),
            SideItem(pygame.Rect(20, 90+2*(ih+isp), sw-10, ih), "settings", "Paramètres", lambda: self.set_side("params")),
            SideItem(pygame.Rect(20, 90+3*(ih+isp), sw-10, ih), "system", "Système", lambda: self.set_side("system")),
        ]
        
        cx = sw + 25
        self.chat = pygame.Rect(cx, chat_top, w - cx - 15, chat_bottom - chat_top)
        self.scrollbar_rect = pygame.Rect(self.chat.right - 8, self.chat.y + 5, 6, self.chat.height - 10)
        
        iy = h - 75
        input_x = 15
        input_width = w - 30 - 200
        self.input_rect = pygame.Rect(input_x, iy, input_width, 50)
        self.mic_rect = pygame.Rect(w - 190, iy + 7, 40, 40)
        self.enter_rect = pygame.Rect(w - 145, iy + 7, 80, 35)
        self.send_btn = Btn(pygame.Rect(w - 55, iy + 7, 45, 35), "Valider", self.send_message, primary=True)
        
        self.theme_btn = pygame.Rect(w - 100, 25, 80, 30)
        self.status = pygame.Rect(15, h - 30, w - 30, 20)
    
    def set_side(self, name):
        self.active_side = name
        if name == "params":
            self.toggle_theme()
        elif name == "agents":
            self.voice.speak("Agents actifs.", add_personality=False)
        elif name == "historique":
            self.voice.speak("Historique.", add_personality=False)
        else:
            self.voice.speak("Système.", add_personality=False)
    
    def toggle_theme(self):
        self.theme_name = "B" if self.theme_name == "A" else "A"
        self.theme = Draw.get_theme(self.theme_name)
        self.settings.set("theme", self.theme_name)
        self.voice.speak(f"Thème {self.theme_name}.", add_personality=False)
    
    def toggle_mic(self):
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            threading.Thread(target=self._process_rec, daemon=True).start()
        else:
            self.is_recording = True
            self.mic_active = True
            self.stt.start_recording()
            self.voice.speak("Je vous écoute...", add_personality=False)
            threading.Timer(10.0, self._auto_stop).start()
    
    def _auto_stop(self):
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            threading.Thread(target=self._process_rec, daemon=True).start()
    
    def _process_rec(self):
        audio = self.stt.stop_recording()
        if audio:
            text = self.stt.transcribe(audio)
            if text:
                self.input_text = text
                self.send_message()
    
    def send_message(self):
        if not self.input_text.strip():
            return
        
        text = self.input_text
        self.input_text = ""
        self.input_active = False
        self.auto_scroll = True
        
        self.messages.append(Msg(text, is_user=True, msg_id=len(self.messages)))
        self.conv.add_message("user", text)
        
        threading.Thread(target=self._ask, args=(text,), daemon=True).start()
    
    def _ask(self, user_text):
        tid = f"thinking_{time.time()}"
        self.messages.append(Msg("Je réfléchis...", is_user=False, msg_id=tid))
        
        try:
            if is_code_request(user_text):
                result = generate_code(user_text)
                if result["status"] == "ok":
                    code = result["code"]
                    path = save_code_to_file(code, f"code_{int(time.time())}.py")
                    reply = f"Code généré : {path}\n\n{code[:200]}{'...' if len(code) > 200 else ''}"
                else:
                    reply = f"Erreur : {result.get('error')}"
            else:
                environment_context = {
                    "os": platform.system(),
                    "ollama": self.ollama_ok,
                    "tools": ["maths", "code", "voix"],
                    "country": None,
                }
                local_results = [
                    self.math_engine.solve(user_text),
                    self.logic_engine.solve(user_text),
                    self.environment_engine.solve(user_text, environment_context),
                    self.translation_engine.solve(user_text),
                ]
                local_result = next((result for result in local_results if result is not None), None)
                if local_result is not None:
                    reply = local_result["response"]
                else:
                    environment = (
                        f"OS={environment_context['os']}; "
                        f"Ollama={'ok' if self.ollama_ok else 'indisponible'}; outils=maths,code,voix"
                    )
                    prompt = self.reasoning.get_enhanced_prompt(user_text, environment=environment)
                    generate_func = (
                        generate_complex
                        if self.reasoning.requires_complex_model(user_text)
                        else generate
                    )
                    result = generate_func(
                        prompt,
                        system=self.reasoning.system_prompt,
                        max_tokens=self.reasoning.get_token_budget(user_text),
                    )
                    reply = result["response"] if result["status"] == "ok" else f"Erreur : {result.get('error')}"
        except Exception as e:
            reply = f"Erreur : {str(e)}"
        
        self.messages = [m for m in self.messages if m.msg_id != tid]
        self.messages.append(Msg(reply, is_user=False, msg_id=f"resp_{time.time()}"))
        self.conv.add_message("assistant", reply, {})
        
        w, h = self.screen.get_size()
        self.settings.set("window_width", w)
        self.settings.set("window_height", h)
        
        self.voice.speak(reply[:150], add_personality=True)
    
    def draw_header(self):
        theme = self.theme
        Draw.panel(self.screen, self.header, theme)
        
        title_font = Fonts.get(22, bold=True)
        title = title_font.render("HARMONIE", True, theme.TEXT)
        title_rect = title.get_rect(center=(self.screen.get_width()//2, self.header.y + 22))
        self.screen.blit(title, title_rect)
        
        sub_font = Fonts.get(12)
        sub_text = "// Assistant IA" if theme.name == "A" else "Assistant IA v2.4"
        sub = sub_font.render(sub_text, True, theme.TEXT_DIM)
        sub_rect = sub.get_rect(center=(self.screen.get_width()//2, self.header.y + 45))
        self.screen.blit(sub, sub_rect)
        
        tb_f = Fonts.get(10)
        tb_s = tb_f.render(f"Thème {self.theme_name}", True, theme.TEXT_DIM)
        self.screen.blit(tb_s, tb_s.get_rect(midright=(self.header.right - 10, self.header.y + 15)))
    
    def draw_sidebar(self):
        theme = self.theme
        Draw.panel(self.screen, self.sidebar, theme)
        for item in self.side_items:
            active = (item.label.lower() == self.active_side or 
                      (self.active_side == "params" and item.label == "Paramètres"))
            item.draw(self.screen, theme, active, self.icon_surfaces)
    
    def draw_chat(self):
        theme = self.theme
        Draw.panel(self.screen, self.chat, theme)
        
        max_w = self.chat.width - 60
        visible_height = self.chat.height - 30
        
        if self.auto_scroll:
            self.scroll_offset = 0
        
        y = self.chat.bottom - 15
        drawn_messages = []
        
        for msg in reversed(self.messages):
            msg_height = self._estimate_height(msg, max_w)
            if y - msg_height < self.chat.y + 15:
                break
            y -= msg_height
            drawn_messages.insert(0, (msg, y))
        
        if self.scroll_offset > 0:
            for i, (msg, my) in enumerate(drawn_messages):
                drawn_messages[i] = (msg, my - self.scroll_offset)
        
        for msg, my in drawn_messages:
            if my + self._estimate_height(msg, max_w) < self.chat.y + 15:
                continue
            if msg.is_user:
                h = msg.draw(self.screen, self.chat.x + 15, my, theme, max_w, self.icon_surfaces)
            else:
                h = msg.draw(self.screen, self.chat.right - 15, my, theme, max_w, self.icon_surfaces)
        
        total_height = sum(self._estimate_height(m, max_w) for m in self.messages)
        if total_height > visible_height:
            Draw.scrollbar(self.screen, self.scrollbar_rect, theme, self.scroll_offset, total_height, visible_height)
    
    def _estimate_height(self, msg, max_w):
        words = msg.text.split(' ')
        lines = 1
        current_width = 0
        font = msg.font
        for word in words:
            test_width = font.size(word)[0] + 5
            if current_width + test_width > max_w - 60:
                lines += 1
                current_width = test_width
            else:
                current_width += test_width
        lh = font.get_height() + 2
        return lines * lh + 24 + 15
    
    def draw_input(self):
        theme = self.theme
        Draw.input_box(self.screen, self.input_rect, theme, text=self.input_text, active=self.input_active)
        
        if self.input_active and int(time.time() * 2) % 2 == 0:
            f = Fonts.get(14)
            if self.input_text:
                tw = f.size(self.input_text)[0]
                cx = self.input_rect.x + 12 + tw
            else:
                cx = self.input_rect.x + 12
            pygame.draw.line(self.screen, theme.ACCENT, (cx, self.input_rect.y+8), (cx, self.input_rect.bottom-8), 2)
        
        # Micro avec icône PNG
        mic_color = theme.ENERGY if self.mic_active else theme.TEXT_DIM
        pygame.draw.circle(self.screen, mic_color, self.mic_rect.center, self.mic_rect.width//2)
        pygame.draw.circle(self.screen, theme.BORDER, self.mic_rect.center, self.mic_rect.width//2, 2)
        
        if "mic" in self.icon_surfaces:
            mic_surf = self.icon_surfaces["mic"]
            target_size = self.mic_rect.width - 12
            if mic_surf.get_width() != target_size:
                mic_surf = pygame.transform.smoothscale(mic_surf, (target_size, target_size))
            if self.mic_active:
                mic_surf = self._recolor_surface(mic_surf, (255, 255, 255))
            self.screen.blit(mic_surf, mic_surf.get_rect(center=self.mic_rect.center))
        
        Draw.button(self.screen, self.enter_rect, "Entrée / Sortie", theme, primary=False)
        self.send_btn.draw(self.screen, theme, self.icon_surfaces)
    
    def _recolor_surface(self, surf, color):
        recolored = surf.copy()
        recolored.fill(color, special_flags=pygame.BLEND_RGBA_MULT)
        return recolored
    
    def draw_status(self):
        theme = self.theme
        ollama = "En ligne" if self.ollama_ok else "Hors ligne"
        model = "Modèle local" if theme.name == "A" else "Connecté"
        text = f"Harmonie  |  {ollama}  •  {model}  |  {len(self.messages)} message{'s' if len(self.messages) > 1 else ''}"
        f = Fonts.get(11)
        ts = f.render(text, True, theme.TEXT_DIM)
        self.screen.blit(ts, (self.status.x + 5, self.status.centery - 7))
    
    def handle_input(self, event):
        if event.type == pygame.VIDEORESIZE:
            nw, nh = max(MIN_W, event.w), max(MIN_H, event.h)
            self.screen = pygame.display.set_mode((nw, nh), pygame.RESIZABLE)
            self.layout()
            self.settings.set("window_width", nw)
            self.settings.set("window_height", nh)
        
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            for item in self.side_items:
                if item.clicked(pos) and item.callback:
                    item.callback()
            
            if self.theme_btn.collidepoint(pos):
                self.toggle_theme()
            
            if self.send_btn.clicked(pos):
                self.send_message()
            
            if self.mic_rect.collidepoint(pos):
                self.toggle_mic()
            
            if self.scrollbar_rect.collidepoint(pos):
                self.auto_scroll = False
                rel_y = pos[1] - self.scrollbar_rect.y
                total_h = sum(self._estimate_height(m, self.chat.width - 60) for m in self.messages)
                visible_h = self.chat.height - 30
                max_scroll = max(0, total_h - visible_h)
                if max_scroll > 0:
                    self.scroll_offset = int((rel_y / self.scrollbar_rect.height) * max_scroll)
            
            for msg in self.messages:
                link = msg.check_link(pos)
                if link:
                    webbrowser.open(link)
                    break
            
            if self.input_rect.collidepoint(pos):
                self.input_active = True
            else:
                self.input_active = False
        
        elif event.type == pygame.MOUSEWHEEL:
            self.auto_scroll = False
            self.scroll_offset += event.y * 40
            max_scroll = max(0, sum(self._estimate_height(m, self.chat.width - 60) for m in self.messages) - (self.chat.height - 30))
            self.scroll_offset = max(0, min(self.scroll_offset, max_scroll))
        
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
            self.t += 0.016
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                self.handle_input(event)
            
            if int(self.t) % 30 == 0:
                self.ollama_ok = healthcheck().get("status") == "ok"
            
            w, h = self.screen.get_size()
            Draw.bg(self.screen, w, h, self.theme, self.t)
            self.draw_header()
            self.draw_sidebar()
            self.draw_chat()
            self.draw_input()
            self.draw_status()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        self.stt.cleanup()
        close_ollama()
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    app = HarmonieApp()
    app.run()
