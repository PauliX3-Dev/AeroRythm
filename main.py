import pygame
import json
import os
import sys

pygame.init()
pygame.mixer.init()

SCREEN_WIDTH, SCREEN_HEIGHT = 1280, 720
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Aero Rhythm")
clock = pygame.time.Clock()

NOTE_COLORS = [
    (0, 162, 232),
    (34, 177, 76),
    (237, 28, 36),
    (255, 201, 14)
]

NOTE_GLOW_COLORS = [
    (180, 235, 255),
    (180, 255, 190),
    (255, 180, 180),
    (255, 240, 180)
]

LANES = 4
SQUARE_SIZE = 75
SPACING = 15
TRACK_WIDTH = LANES * (SQUARE_SIZE + SPACING) + SPACING
TRACK_X = SCREEN_WIDTH - TRACK_WIDTH - 40
HIT_Y = 580
NOTE_SPEED = 0.85


def load_background():
    possible_names = ["backg_2.jpg", "backg.jpg", "bg.png"]
    for name in possible_names:
        if os.path.exists(name):
            bg = pygame.image.load(name).convert()
            return pygame.transform.scale(bg, (SCREEN_WIDTH, SCREEN_HEIGHT))

    fallback = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fallback.fill((10, 30, 60))
    return fallback


BG_IMAGE = load_background()


def load_psych_chart(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    parsed_notes = []
    sections = data.get("song", {}).get("notes", [])

    for section in sections:
        must_hit = section.get("mustHitSection", True)
        section_notes = section.get("sectionNotes", [])

        for note in section_notes:
            time_ms = note[0]
            lane = int(note[1])

            if must_hit:
                if lane >= 4: continue
            else:
                if lane < 4: continue
                lane = lane % 4

            parsed_notes.append({
                "time": time_ms,
                "lane": lane % 4,
                "hit": False
            })

    parsed_notes.sort(key=lambda x: x["time"])
    return parsed_notes


class AeroRhythm:
    def __init__(self):
        self.state = "MAIN_MENU"  # MAIN_MENU, SONG_SELECT, OPTIONS, GAMEPLAY, RESULTS
        self.songs_dir = "songs"
        self.song_list = self.get_song_list()
        self.selected_song_index = 0

        self.main_menu_options = ["Songs", "Options", "Exit"]
        self.selected_main_option = 0
        self.keys = [pygame.K_d, pygame.K_f, pygame.K_j, pygame.K_k]
        self.volume = 0.8
        pygame.mixer.music.set_volume(self.volume)

        self.options_menu = ["Key 1", "Key 2", "Key 3", "Key 4", "Volume", "Back"]
        self.selected_option_index = 0
        self.rebinding_key = -1

        self.font_title = pygame.font.SysFont("Segoe UI", 42, bold=True)
        self.font = pygame.font.SysFont("Segoe UI", 32, bold=True)
        self.small_font = pygame.font.SysFont("Segoe UI", 22)

        self.notes = []
        self.total_notes = 0
        self.score = 0
        self.combo = 0
        self.max_combo = 0
        self.hits = 0
        self.misses = 0
        self.song_start_time = 0
        self.song_finished = False

    def get_song_list(self):
        if not os.path.exists(self.songs_dir):
            os.makedirs(self.songs_dir)
        return [d for d in os.listdir(self.songs_dir) if os.path.isdir(os.path.join(self.songs_dir, d))]

    def start_song(self):
        if not self.song_list: return
        song_folder = os.path.join(self.songs_dir, self.song_list[self.selected_song_index])

        json_file = next((os.path.join(song_folder, f) for f in os.listdir(song_folder) if f.endswith('.json')), None)
        audio_file = next(
            (os.path.join(song_folder, f) for f in os.listdir(song_folder) if f.endswith(('.mp3', '.ogg'))), None)

        if json_file and audio_file:
            self.notes = load_psych_chart(json_file)
            self.total_notes = len(self.notes)
            self.score = 0
            self.combo = 0
            self.max_combo = 0
            self.hits = 0
            self.misses = 0
            self.song_finished = False

            pygame.mixer.music.load(audio_file)
            pygame.mixer.music.play()
            self.song_start_time = pygame.time.get_ticks()
            self.state = "GAMEPLAY"

    def run(self):
        running = True
        while running:
            dt = clock.tick(60)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                if self.state == "MAIN_MENU":
                    self.handle_main_menu_input(event)
                elif self.state == "SONG_SELECT":
                    self.handle_song_select_input(event)
                elif self.state == "OPTIONS":
                    self.handle_options_input(event)
                elif self.state == "GAMEPLAY":
                    self.handle_gameplay_input(event)
                elif self.state == "RESULTS":
                    self.handle_results_input(event)

            if self.state == "MAIN_MENU":
                self.draw_main_menu()
            elif self.state == "SONG_SELECT":
                self.draw_song_select()
            elif self.state == "OPTIONS":
                self.draw_options()
            elif self.state == "GAMEPLAY":
                self.update_gameplay()
                self.draw_gameplay()
            elif self.state == "RESULTS":
                self.draw_results()

            pygame.display.flip()

        pygame.quit()
        sys.exit()

    # --- MENÚ PRINCIPAL ---
    def handle_main_menu_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected_main_option = (self.selected_main_option - 1) % len(self.main_menu_options)
            elif event.key == pygame.K_DOWN:
                self.selected_main_option = (self.selected_main_option + 1) % len(self.main_menu_options)
            elif event.key == pygame.K_RETURN:
                choice = self.main_menu_options[self.selected_main_option]
                if choice == "Songs":
                    self.state = "SONG_SELECT"
                elif choice == "Options":
                    self.state = "OPTIONS"
                elif choice == "Exit":
                    pygame.quit()
                    sys.exit()

    def draw_main_menu(self):
        screen.blit(BG_IMAGE, (0, 0))

        overlay = pygame.Surface((500, 400), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (100, 150))

        title = self.font_title.render("Aero Rhythm", True, (255, 255, 255))
        screen.blit(title, (140, 180))

        for i, opt in enumerate(self.main_menu_options):
            color = (0, 220, 255) if i == self.selected_main_option else (220, 220, 220)
            txt = self.font.render(f"> {opt}" if i == self.selected_main_option else f"  {opt}", True, color)
            screen.blit(txt, (160, 270 + i * 55))

    # --- MENÚ SELECCIÓN DE CANCIONES ---
    def handle_song_select_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.state = "MAIN_MENU"
            elif event.key == pygame.K_UP:
                self.selected_song_index = (self.selected_song_index - 1) % max(1, len(self.song_list))
            elif event.key == pygame.K_DOWN:
                self.selected_song_index = (self.selected_song_index + 1) % max(1, len(self.song_list))
            elif event.key == pygame.K_RETURN:
                self.start_song()

    def draw_song_select(self):
        screen.blit(BG_IMAGE, (0, 0))

        overlay = pygame.Surface((600, 500), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (100, 100))

        title = self.font_title.render("Seleccion de Canciones", True, (255, 255, 255))
        screen.blit(title, (130, 130))

        if not self.song_list:
            msg = self.small_font.render("Sin canciones en /songs/", True, (200, 200, 200))
            screen.blit(msg, (130, 220))
            return

        for i, song in enumerate(self.song_list):
            color = (0, 220, 255) if i == self.selected_song_index else (220, 220, 220)
            txt = self.font.render(f"> {song}" if i == self.selected_song_index else f"  {song}", True, color)
            screen.blit(txt, (150, 220 + i * 50))

        hint = self.small_font.render("ENTER: Jugar | ESC: Volver al menu", True, (180, 180, 180))
        screen.blit(hint, (130, 550))

    # --- MENÚ DE OPCIONES ---
    def handle_options_input(self, event):
        if event.type == pygame.KEYDOWN:
            if self.rebinding_key != -1:
                # Asignar nueva tecla
                self.keys[self.rebinding_key] = event.key
                self.rebinding_key = -1
                return

            if event.key == pygame.K_ESCAPE:
                self.state = "MAIN_MENU"
            elif event.key == pygame.K_UP:
                self.selected_option_index = (self.selected_option_index - 1) % len(self.options_menu)
            elif event.key == pygame.K_DOWN:
                self.selected_option_index = (self.selected_option_index + 1) % len(self.options_menu)
            elif event.key == pygame.K_LEFT:
                if self.options_menu[self.selected_option_index] == "Volume":
                    self.volume = max(0.0, round(self.volume - 0.1, 1))
                    pygame.mixer.music.set_volume(self.volume)
            elif event.key == pygame.K_RIGHT:
                if self.options_menu[self.selected_option_index] == "Volume":
                    self.volume = min(1.0, round(self.volume + 0.1, 1))
                    pygame.mixer.music.set_volume(self.volume)
            elif event.key == pygame.K_RETURN:
                idx = self.selected_option_index
                if idx < 4:  # Rebind Teclas 1 a 4
                    self.rebinding_key = idx
                elif self.options_menu[idx] == "Back":
                    self.state = "MAIN_MENU"

    def draw_options(self):
        screen.blit(BG_IMAGE, (0, 0))

        overlay = pygame.Surface((600, 520), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (100, 100))

        title = self.font_title.render("Opciones", True, (255, 255, 255))
        screen.blit(title, (130, 120))

        for i, opt in enumerate(self.options_menu):
            color = (0, 220, 255) if i == self.selected_option_index else (220, 220, 220)

            if i < 4:
                key_name = pygame.key.name(self.keys[i]).upper()
                val_text = " Presiona una tecla..." if self.rebinding_key == i else f": [{key_name}]"
                label = f"{opt}{val_text}"
            elif opt == "Volume":
                label = f"Volumen: < {int(self.volume * 100)}% >"
            else:
                label = opt

            txt = self.font.render(f"> {label}" if i == self.selected_option_index else f"  {label}", True, color)
            screen.blit(txt, (150, 200 + i * 50))

        hint = self.small_font.render("FLECHAS: Navegar/Ajustar | ENTER: Seleccionar | ESC: Volver", True,
                                      (180, 180, 180))
        screen.blit(hint, (110, 570))

    # --- GAMEPLAY ---
    def handle_gameplay_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.mixer.music.stop()
                self.state = "SONG_SELECT"
                return

            if event.key in self.keys:
                lane_pressed = self.keys.index(event.key)
                current_time = pygame.time.get_ticks() - self.song_start_time

                for note in self.notes:
                    if note["lane"] == lane_pressed and not note["hit"]:
                        if abs(note["time"] - current_time) < 120:
                            note["hit"] = True
                            self.score += 100
                            self.hits += 1
                            self.combo += 1
                            if self.combo > self.max_combo:
                                self.max_combo = self.combo
                            break

    def update_gameplay(self):
        current_time = pygame.time.get_ticks() - self.song_start_time

        # Procesar Misses
        for note in self.notes:
            if not note["hit"] and (current_time - note["time"]) > 150:
                note["hit"] = True
                self.misses += 1
                self.combo = 0

        # Terminar canción cuando la música se detiene y todas las notas pasaron
        if not pygame.mixer.music.get_busy() and not self.song_finished:
            if self.notes and (current_time > self.notes[-1]["time"] + 1000):
                self.song_finished = True
                self.state = "RESULTS"

    def draw_gameplay(self):
        screen.blit(BG_IMAGE, (0, 0))
        current_time = pygame.time.get_ticks() - self.song_start_time

        # Overlay Glass derecho
        glass_overlay = pygame.Surface((TRACK_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        glass_overlay.fill((0, 0, 0, 120))
        screen.blit(glass_overlay, (TRACK_X, 0))

        pressed_keys = pygame.key.get_pressed()

        # Receptores
        for i in range(LANES):
            x = TRACK_X + SPACING + i * (SQUARE_SIZE + SPACING)
            y = HIT_Y
            is_pressed = pressed_keys[self.keys[i]]
            color = NOTE_GLOW_COLORS[i] if is_pressed else NOTE_COLORS[i]
            rect = pygame.Rect(x, y, SQUARE_SIZE, SQUARE_SIZE)

            if is_pressed:
                pygame.draw.rect(screen, color, rect, border_radius=12)
                pygame.draw.rect(screen, (255, 255, 255), rect, width=4, border_radius=12)
            else:
                pygame.draw.rect(screen, color, rect, width=4, border_radius=12)

        # Notas cayendo
        for note in self.notes:
            if note["hit"]: continue

            time_until_hit = note["time"] - current_time
            note_y = HIT_Y - (time_until_hit * NOTE_SPEED)

            if -100 <= note_y <= SCREEN_HEIGHT:
                lane = note["lane"]
                x = TRACK_X + SPACING + lane * (SQUARE_SIZE + SPACING)
                note_rect = pygame.Rect(x, note_y, SQUARE_SIZE, SQUARE_SIZE)

                pygame.draw.rect(screen, NOTE_COLORS[lane], note_rect, border_radius=10)
                pygame.draw.rect(screen, (255, 255, 255), note_rect, width=2, border_radius=10)
                shiny_rect = pygame.Rect(x + 5, note_y + 5, SQUARE_SIZE - 10, (SQUARE_SIZE // 2) - 5)
                pygame.draw.rect(screen, (255, 255, 255, 80), shiny_rect, border_radius=6)

        # UI Score / Combo
        score_surface = self.font.render(f"Score: {self.score}", True, (255, 255, 255))
        combo_surface = self.font.render(f"Combo: {self.combo}", True, (255, 255, 255))
        screen.blit(score_surface, (40, 40))
        screen.blit(combo_surface, (40, 85))

    # --- PANTALLA DE RESULTADOS ---
    def handle_results_input(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
                self.state = "SONG_SELECT"

    def draw_results(self):
        screen.blit(BG_IMAGE, (0, 0))

        overlay = pygame.Surface((600, 500), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (340, 110))

        title = self.font_title.render("¡RESULTADOS!", True, (0, 220, 255))
        screen.blit(title, (380, 140))

        # Cálculo de Rango
        accuracy = (self.hits / self.total_notes * 100) if self.total_notes > 0 else 0
        if accuracy >= 95:
            rank, r_color = "S", (255, 215, 0)
        elif accuracy >= 85:
            rank, r_color = "A", (50, 255, 50)
        elif accuracy >= 70:
            rank, r_color = "B", (0, 200, 255)
        elif accuracy >= 50:
            rank, r_color = "C", (255, 165, 0)
        else:
            rank, r_color = "F", (255, 50, 50)

        rank_txt = self.font_title.render(f"Rango: {rank}", True, r_color)
        score_txt = self.font.render(f"Puntuación: {self.score}", True, (255, 255, 255))
        combo_txt = self.font.render(f"Max Combo: {self.max_combo}", True, (255, 255, 255))
        hits_txt = self.font.render(f"Aciertos: {self.hits}", True, (100, 255, 100))
        misses_txt = self.font.render(f"Fallos: {self.misses}", True, (255, 100, 100))
        acc_txt = self.font.render(f"Precision: {accuracy:.1f}%", True, (220, 220, 220))

        screen.blit(rank_txt, (380, 210))
        screen.blit(score_txt, (380, 270))
        screen.blit(combo_txt, (380, 320))
        screen.blit(hits_txt, (380, 370))
        screen.blit(misses_txt, (380, 420))
        screen.blit(acc_txt, (380, 470))

        hint = self.small_font.render("Presiona ENTER o ESC para continuar", True, (180, 180, 180))
        screen.blit(hint, (380, 540))


if __name__ == "__main__":
    game = AeroRhythm()
    game.run()
