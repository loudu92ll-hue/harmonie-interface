"""
Harmonie - Application
Thème A : Verre Dépoli | Thème B : Carbone Mat & Néon
Mémoire de conversation | Panneaux Historique, Paramètres, Système
"""
import pygame
import sys
import time
import threading
import webbrowser
import re
import os
from ui.mystical_theme import Fonts, Draw, ThemeA, ThemeB
from ui.icons import load_all_icons
from harmonie_connectors.ollama_client import generate, chat, healthcheck, close as close_ollama
from harmonie_core.voice_modulator import HarmonieVoice
from harmonie_core.conversation_manager import ConversationManager
from harmonie_core.speech_to_text import SpeechToText
from harmonie_core.settings_manager import SettingsManager
from harmonie_core.reasoning_engine import ReasoningEngine
from harmonie_core.code_generator import is_code_request, generate_code, save_code_to_file

MIN_W, MIN_H = 800, 600
FPS = 60
HISTORY_DEPTH = 12   # nombre de messages passés envoyés au modèle comme mémoire

# Événement personnalisé : la réponse du modèle est arrivée (thread réseau -> UI)
EVENT_REPLY = pygame.USEREVENT + 1

WELCOME = "Bonjour ! Comment puis-je vous aider aujourd'hui ?"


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
                lt = "Lien : " + link[:30] + ("..." if len(link) > 30 else "")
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

        # Taille sauvegardée + centrage
        w = max(MIN_W, self.settings.get("window_width", 1000))
        h = max(MIN_H, self.settings.get("window_height", 700))
        info = pygame.display.Info()
        x = max(0, (info.current_w - w) // 2)
        y = max(0, (info.current_h - h) // 2)
        os.environ['SDL_VIDEO_WINDOW_POS'] = f"{x},{y}"

        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
        pygame.display.set_caption("Harmonie - Assistant IA")
        self.clock = pygame.time.Clock()
        self.running = True
        self.t = 0

        # Composants
        self.voice = HarmonieVoice()
        self.voice_profiles = self.voice.get_available_profiles()
        self.voice.set_profile(self.settings.get("voice_profile", "chaleureuse"))
        self.tts_enabled = bool(self.settings.get("tts_enabled", True))
        self.conv = ConversationManager()
        self.stt = SpeechToText()
        self.reasoning = ReasoningEngine()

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
        self.pending = False        # une réponse est en cours de génération
        self.last_latency = None    # latence de la dernière réponse (secondes)
        self.ollama_ok = healthcheck().get("status") == "ok"
        self.active_side = "agents"
        self.scroll_offset = 0
        self.auto_scroll = True
        self.history_items = []
        self.history_rows = []      # (rect, conv) cliquables
        self.param_rows = []        # (rect, kind) cliquables

        self._load_history()
        self.layout()

    # --- Historique / conversations ---

    def _load_history(self):
        """Recharge la conversation courante depuis la sauvegarde"""
        saved = self.conv.get_messages()
        if saved:
            for m in saved:
                self.messages.append(Msg(m["content"], is_user=(m["role"] == "user")))
        else:
            self.messages.append(Msg(WELCOME, is_user=False))
            self.conv.add_message("assistant", WELCOME)

    def new_conversation(self):
        """Démarre une nouvelle conversation"""
        self.conv.new_conversation()
        self.messages = [Msg(WELCOME, is_user=False)]
        self.conv.add_message("assistant", WELCOME)
        self.scroll_offset = 0
        self.auto_scroll = True
        self.set_side("agents")
        self._speak("Nouvelle conversation.")

    def load_conversation(self, conv_id):
        """Charge une conversation sauvegardée dans le chat"""
        if not self.conv.set_current(conv_id):
            return
        saved = self.conv.get_messages()
        self.messages = [Msg(m["content"], is_user=(m["role"] == "user")) for m in saved]
        if not self.messages:
            self.messages = [Msg(WELCOME, is_user=False)]
            self.conv.add_message("assistant", WELCOME)
        self.scroll_offset = 0
        self.auto_scroll = True
        self.set_side("agents")
        self._speak("Conversation chargée.")

    # --- Layout ---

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
            SideItem(pygame.Rect(20, 90+2*(ih+isp), sw-10, ih), "settings", "Paramètres", lambda: self.set_side("paramètres")),
            SideItem(pygame.Rect(20, 90+3*(ih+isp), sw-10, ih), "system", "Système", lambda: self.set_side("système")),
        ]

        cx = sw + 25
        self.chat = pygame.Rect(cx, chat_top, w - cx - 15, chat_bottom - chat_top)
        self.scrollbar_rect = pygame.Rect(self.chat.right - 8, self.chat.y + 5, 6, self.chat.height - 10)

        iy = h - 75
        input_x = 15
        input_width = w - 30 - 200
        self.input_rect = pygame.Rect(input_x, iy, input_width, 50)
        self.mic_rect = pygame.Rect(w - 190, iy + 7, 40, 40)
        self.new_conv_btn = Btn(pygame.Rect(w - 145, iy + 7, 80, 35), "Nouvelle conv.", self.new_conversation, primary=False)
        self.send_btn = Btn(pygame.Rect(w - 55, iy + 7, 45, 35), "Valider", self.send_message, primary=True)
        self.hist_new_conv_btn = Btn(pygame.Rect(0, 0, 220, 34), "+ Nouvelle conversation", self.new_conversation, primary=True)

        self.theme_btn = pygame.Rect(w - 100, 25, 80, 30)
        self.status = pygame.Rect(15, h - 30, w - 30, 20)

    def set_side(self, name):
        self.active_side = name
        if name == "historique":
            self.history_items = list(reversed(self.conv.list_conversations()))

    # --- Voix ---

    def _speak(self, text, add_personality=False, context="neutral"):
        if not self.tts_enabled:
            return
        try:
            self.voice.speak(text[:150], add_personality=add_personality, context=context)
        except Exception:
            pass

    def toggle_theme(self):
        self.theme_name = "B" if self.theme_name == "A" else "A"
        self.theme = Draw.get_theme(self.theme_name)
        self.settings.set("theme", self.theme_name)
        self._speak(f"Thème {self.theme_name}.")

    def cycle_voice(self):
        try:
            idx = self.voice_profiles.index(self.settings.get("voice_profile", "chaleureuse"))
        except ValueError:
            idx = 0
        new_profile = self.voice_profiles[(idx + 1) % len(self.voice_profiles)]
        self.voice.set_profile(new_profile)
        self.settings.set("voice_profile", new_profile)
        self._speak(f"Voix {new_profile}.")

    def toggle_tts(self):
        self.tts_enabled = not self.tts_enabled
        self.settings.set("tts_enabled", self.tts_enabled)

    # --- Micro ---

    def toggle_mic(self):
        if self.is_recording:
            self.is_recording = False
            self.mic_active = False
            threading.Thread(target=self._process_rec, daemon=True).start()
        else:
            self.is_recording = True
            self.mic_active = True
            self.stt.start_recording()
            self._speak("Je vous écoute...")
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

    # --- Envoi / réception ---

    def send_message(self):
        if not self.input_text.strip():
            return

        text = self.input_text
        self.input_text = ""
        self.input_active = False
        self.auto_scroll = True

        self.messages.append(Msg(text, is_user=True, msg_id=len(self.messages)))
        self.conv.add_message("user", text)
        self.pending = True

        threading.Thread(target=self._ask, args=(text,), daemon=True).start()

    def _ask(self, user_text):
        """Thread réseau : construit le prompt avec mémoire et appelle Ollama.
        Ne touche PAS à self.messages : le résultat est posté comme événement Pygame."""
        start = time.time()
        try:
            if is_code_request(user_text):
                result = generate_code(user_text)
                if result["status"] == "ok":
                    code = result["code"]
                    path = save_code_to_file(code, f"code_{int(time.time())}.py")
                    reply = f"Code généré : {path}\n\n{code[:400]}{'...' if len(code) > 400 else ''}"
                else:
                    reply = f"Erreur : {result.get('error')}"
                latency = round(time.time() - start, 2)
            else:
                # Mémoire : on envoie l'historique de la conversation courante
                history = self.conv.get_messages(limit=HISTORY_DEPTH)
                messages = [{"role": m["role"], "content": m["content"]} for m in history]
                if not messages or messages[-1]["role"] != "user":
                    messages.append({"role": "user", "content": user_text})
                messages.insert(0, {"role": "system", "content": self.reasoning.get_system_prompt(user_text)})
                result = chat(messages)
                if result["status"] == "ok":
                    reply = result["response"]
                else:
                    reply = f"Erreur : {result.get('error')}"
                latency = result.get("elapsed_s", 0)
        except Exception as e:
            reply = f"Erreur : {str(e)}"
            latency = 0

        try:
            pygame.event.post(pygame.event.Event(EVENT_REPLY, {"reply": reply, "latency": latency}))
        except Exception:
            pass

    def _on_reply(self, reply, latency):
        """Réception de la réponse dans le thread principal (thread-safe)"""
        self.last_latency = latency
        self.pending = False
        self.messages.append(Msg(reply, is_user=False, msg_id=f"resp_{time.time()}"))
        self.conv.add_message("assistant", reply, {})
        self.auto_scroll = True
        self._speak(reply, add_personality=True)

    # --- Dessin : en-tête, sidebar, statut ---

    def draw_header(self):
        theme = self.theme
        Draw.panel(self.screen, self.header, theme)

        title_font = Fonts.get(22, bold=True)
        title = title_font.render("HARMONIE", True, theme.TEXT)
        title_rect = title.get_rect(center=(self.screen.get_width()//2, self.header.y + 22))
        self.screen.blit(title, title_rect)

        sub_font = Fonts.get(12)
        sub_text = "// Assistant IA" if theme.name == "A" else "Assistant IA v2.5"
        sub = sub_font.render(sub_text, True, theme.TEXT_DIM)
        sub_rect = sub.get_rect(center=(self.screen.get_width()//2, self.header.y + 45))
        self.screen.blit(sub, sub_rect)

        tb_f = Fonts.get(10)
        tb_s = tb_f.render(f"Thème {self.theme_name}", True, theme.TEXT_DIM)
        self.screen.blit(tb_s, tb_s.get_rect(midright=(self.header.right - 10, self.header.y + 15)))

    def draw_sidebar(self):
        theme = self.theme
        Draw.panel(self.screen, self.sidebar, theme)
        active_map = {"Agents": "agents", "Historique": "historique", "Paramètres": "paramètres", "Système": "système"}
        for item in self.side_items:
            active = (active_map.get(item.label) == self.active_side)
            item.draw(self.screen, theme, active, self.icon_surfaces)

    def draw_status(self):
        theme = self.theme
        ollama = "En ligne" if self.ollama_ok else "Hors ligne"
        state = "réfléchit..." if self.pending else f"{len(self.messages)} message{'s' if len(self.messages) > 1 else ''}"
        text = f"Harmonie  |  Ollama {ollama}  •  {state}"
        f = Fonts.get(11)
        ts = f.render(text, True, theme.TEXT_DIM)
        self.screen.blit(ts, (self.status.x + 5, self.status.centery - 7))

    # --- Dessin : chat (vue Agents) ---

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
            if msg.is_user:
                msg.draw(self.screen, self.chat.x + 15, my, theme, max_w, self.icon_surfaces)
            else:
                msg.draw(self.screen, self.chat.right - 15, my, theme, max_w, self.icon_surfaces)

        # Indicateur "Harmonie réfléchit..." pendant la génération
        if self.pending:
            dots = "." * (1 + int(self.t * 2) % 3)
            Draw.message(self.screen, self.chat.right - 15, self.chat.bottom - 80,
                         f"Harmonie réfléchit{dots}", False, theme, Fonts.get(15), max_w, self.icon_surfaces)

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

    # --- Dessin : panneau Historique ---

    def draw_history_panel(self):
        theme = self.theme
        Draw.panel(self.screen, self.chat, theme)

        f_title = Fonts.get(18, bold=True)
        ts = f_title.render("Historique des conversations", True, theme.TEXT)
        self.screen.blit(ts, (self.chat.x + 20, self.chat.y + 18))

        self.hist_new_conv_btn.rect = pygame.Rect(self.chat.x + 20, self.chat.y + 55, 220, 34)
        self.hist_new_conv_btn.draw(self.screen, theme, self.icon_surfaces)

        self.history_rows = []
        row_h = 34
        y = self.chat.y + 110
        items = self.history_items

        if not items:
            f = Fonts.get(13)
            es = f.render("Aucune conversation sauvegardée.", True, theme.TEXT_DIM)
            self.screen.blit(es, (self.chat.x + 20, y + 10))
            return

        f = Fonts.get(13)
        f_dim = Fonts.get(11)
        for conv in items:
            if y + row_h > self.chat.bottom - 15:
                break
            rect = pygame.Rect(self.chat.x + 20, y, self.chat.width - 40, row_h - 4)
            hovered = rect.collidepoint(pygame.mouse.get_pos())

            bg = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            if theme.name == "A":
                color = (60, 70, 100, 160) if hovered else (40, 44, 58, 90)
            else:
                color = (45, 45, 55, 255) if hovered else (30, 30, 36, 255)
            pygame.draw.rect(bg, color, bg.get_rect(), border_radius=8)
            self.screen.blit(bg, rect.topleft)

            label = f"{conv['created_at'][:16].replace('T', ' ')}"
            count = f"{conv['message_count']} messages"
            ls = f.render(label, True, theme.TEXT if hovered else theme.TEXT_DIM)
            cs = f_dim.render(count, True, theme.TEXT_DIM)
            self.screen.blit(ls, (rect.x + 12, rect.y + 7))
            self.screen.blit(cs, cs.get_rect(midright=(rect.right - 12, rect.centery)))

            self.history_rows.append((rect, conv))
            y += row_h

    # --- Dessin : panneau Paramètres ---

    def draw_params_panel(self):
        theme = self.theme
        Draw.panel(self.screen, self.chat, theme)

        f_title = Fonts.get(18, bold=True)
        ts = f_title.render("Paramètres", True, theme.TEXT)
        self.screen.blit(ts, (self.chat.x + 20, self.chat.y + 18))

        self.param_rows = []
        theme_label = "Verre Dépoli" if self.theme_name == "A" else "Carbone Mat & Néon"
        rows = [
            ("theme", f"Thème : {self.theme_name} ({theme_label})", "Cliquer pour changer de thème"),
            ("voice", f"Voix : {self.settings.get('voice_profile', 'chaleureuse')}", "Cliquer pour changer de profil de voix"),
            ("tts", f"Synthèse vocale : {'activée' if self.tts_enabled else 'désactivée'}", "Cliquer pour activer/désactiver la voix"),
        ]

        f = Fonts.get(14)
        f_hint = Fonts.get(11)
        y = self.chat.y + 70
        for kind, label, hint in rows:
            rect = pygame.Rect(self.chat.x + 20, y, self.chat.width - 40, 52)
            hovered = rect.collidepoint(pygame.mouse.get_pos())

            bg = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            if theme.name == "A":
                color = (60, 70, 100, 160) if hovered else (40, 44, 58, 90)
            else:
                color = (45, 45, 55, 255) if hovered else (30, 30, 36, 255)
            pygame.draw.rect(bg, color, bg.get_rect(), border_radius=8)
            self.screen.blit(bg, rect.topleft)

            ls = f.render(label, True, theme.TEXT)
            hs = f_hint.render(hint, True, theme.TEXT_DIM)
            self.screen.blit(ls, (rect.x + 14, rect.y + 8))
            self.screen.blit(hs, (rect.x + 14, rect.y + 28))

            self.param_rows.append((rect, kind))
            y += 64

    # --- Dessin : panneau Système ---

    def draw_system_panel(self):
        theme = self.theme
        Draw.panel(self.screen, self.chat, theme)

        f_title = Fonts.get(18, bold=True)
        ts = f_title.render("Système", True, theme.TEXT)
        self.screen.blit(ts, (self.chat.x + 20, self.chat.y + 18))

        health = healthcheck()
        lines = [
            f"Ollama : {'en ligne' if health.get('status') == 'ok' else 'hors ligne'}",
            f"Modèles disponibles : {health.get('models', 0)}",
        ]
        for m in (health.get("model_list") or [])[:5]:
            lines.append(f"   - {m}")
        if self.last_latency is not None:
            lines.append(f"Dernière latence : {self.last_latency} s")
        lines.append(f"Messages dans la conversation courante : {len(self.messages)}")
        lines.append(f"Conversations sauvegardées : {len(self.conv.list_conversations())}")
        lines.append(f"Profils de voix : {', '.join(self.voice_profiles)}")
        lines.append(f"Thème actif : {self.theme_name}")

        f = Fonts.get(14)
        y = self.chat.y + 70
        for line in lines:
            ls = f.render(line, True, theme.TEXT)
            self.screen.blit(ls, (self.chat.x + 25, y))
            y += 26

    # --- Dessin : zone de saisie ---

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
        pygame.draw.circle(self.screen, theme.BORDER_SOLID if theme.name == "A" else theme.BORDER,
                           self.mic_rect.center, self.mic_rect.width//2, 2)

        if "mic" in self.icon_surfaces:
            mic_surf = self.icon_surfaces["mic"]
            target_size = self.mic_rect.width - 12
            if mic_surf.get_width() != target_size:
                mic_surf = pygame.transform.smoothscale(mic_surf, (target_size, target_size))
            if self.mic_active:
                mic_surf = self._recolor_surface(mic_surf, (255, 255, 255))
            self.screen.blit(mic_surf, mic_surf.get_rect(center=self.mic_rect.center))

        self.new_conv_btn.draw(self.screen, theme, self.icon_surfaces)
        self.send_btn.draw(self.screen, theme, self.icon_surfaces)

    def _recolor_surface(self, surf, color):
        recolored = surf.copy()
        recolored.fill(color, special_flags=pygame.BLEND_RGBA_MULT)
        return recolored

    # --- Entrées ---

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
                    return

            if self.theme_btn.collidepoint(pos):
                self.toggle_theme()
                return

            if self.active_side == "agents":
                if self.send_btn.clicked(pos):
                    self.send_message()
                elif self.new_conv_btn.clicked(pos):
                    self.new_conversation()
                elif self.mic_rect.collidepoint(pos):
                    self.toggle_mic()
                elif self.scrollbar_rect.collidepoint(pos):
                    self.auto_scroll = False
                    rel_y = pos[1] - self.scrollbar_rect.y
                    total_h = sum(self._estimate_height(m, self.chat.width - 60) for m in self.messages)
                    visible_h = self.chat.height - 30
                    max_scroll = max(0, total_h - visible_h)
                    if max_scroll > 0:
                        self.scroll_offset = int((rel_y / self.scrollbar_rect.height) * max_scroll)
                else:
                    link_clicked = False
                    for msg in self.messages:
                        link = msg.check_link(pos)
                        if link:
                            webbrowser.open(link)
                            link_clicked = True
                            break
                    if not link_clicked:
                        self.input_active = self.input_rect.collidepoint(pos)

            elif self.active_side == "historique":
                if self.hist_new_conv_btn.clicked(pos):
                    self.new_conversation()
                    return
                for rect, conv in self.history_rows:
                    if rect.collidepoint(pos):
                        self.load_conversation(conv["id"])
                        return

            elif self.active_side == "paramètres":
                for rect, kind in self.param_rows:
                    if rect.collidepoint(pos):
                        if kind == "theme":
                            self.toggle_theme()
                        elif kind == "voice":
                            self.cycle_voice()
                        elif kind == "tts":
                            self.toggle_tts()
                        return

            # vue système : aucune interaction

        elif event.type == pygame.MOUSEWHEEL and self.active_side == "agents":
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

    # --- Boucle principale ---

    def run(self):
        while self.running:
            self.t += 0.016

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == EVENT_REPLY:
                    self._on_reply(event.reply, event.latency)
                else:
                    self.handle_input(event)

            if int(self.t) % 30 == 0:
                self.ollama_ok = healthcheck().get("status") == "ok"

            w, h = self.screen.get_size()
            Draw.bg(self.screen, w, h, self.theme, self.t)
            self.draw_header()
            self.draw_sidebar()

            if self.active_side == "agents":
                self.draw_chat()
            elif self.active_side == "historique":
                self.draw_history_panel()
            elif self.active_side == "paramètres":
                self.draw_params_panel()
            else:
                self.draw_system_panel()

            self.draw_input()
            self.draw_status()

            pygame.display.flip()
            self.clock.tick(FPS)

        # Sauvegarde de la taille de fenêtre à la fermeture
        try:
            self.settings.set("window_width", self.screen.get_width())
            self.settings.set("window_height", self.screen.get_height())
        except Exception:
            pass
        self.stt.cleanup()
        close_ollama()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    app = HarmonieApp()
    app.run()
