"""
FÜNF NIGHTS AT SCHUCHTERS
A parody of Five Nights at Freddy's 1 - School Edition
Survive the night shift. Schuchter is watching...
"""

import pygame
import random
import math
import os
import sys
import traceback
import asyncio

# ============ CONFIG ============
WIDTH, HEIGHT = 1280, 720
FPS = 60

# Colors - dark, tense atmosphere
BLACK = (10, 10, 15)
DARK_GRAY = (25, 25, 35)
GRAY = (60, 60, 75)
LIGHT_GRAY = (120, 120, 140)
RED = (180, 50, 50)
DARK_RED = (100, 25, 25)
GREEN = (50, 150, 80)
AMBER = (255, 180, 50)
WHITE = (240, 240, 245)
CAMERA_GREEN = (30, 80, 40)

# Camera indices: 0-11 = camera rooms. Non-camera rooms (like doors/office) use separate indices.
ROOM_NAMES = [
    "1A Classroom",        # 0
    "East Hallway",        # 1
    "Cafeteria",           # 2
    "West Hallway",        # 3
    "Teachers' Lounge",    # 4
    "Principal's Office",  # 5
    "Music Class",         # 6
    "Gym",                 # 7
    "Staircase",           # 8
    "Lockers",             # 9
    "Entrance",            # 10
    "Storage"              # 11 (spare)
]

# Non-camera logical room indices for pathing
RIGHT_DOOR_INDEX = 100
OFFICE_INDEX = 101

# Schuchter enters ONLY from the right door and must go through every room in this order:
SCHUCHTER_PATH = [0, 1, 2, 3, 4, 5, RIGHT_DOOR_INDEX]  # 0=start -> ... -> 5=Principal's Office -> door -> Office
# Spieß starts in Cafeteria (2), then moves through East Hallway (1) into the Office
SPIESS_PATH = [2, 1, OFFICE_INDEX]

# Music Teacher: Music Class -> Staircase -> Entrance -> then merges into Schuchter's route
MUSIC_TEACHER_PATH = [6, 8, 10] + SCHUCHTER_PATH[1:]
# Gym Teacher: Gym -> Lockers -> Entrance -> then merges into Schuchter's route
GYM_TEACHER_PATH = [7, 9, 10] + SCHUCHTER_PATH[1:]
# Religion Teacher: Teachers' Lounge -> East Hallway -> Cafeteria -> West Hallway -> Office (refills power, no jumpscare)
RELIGION_TEACHER_PATH = [4, 1, 2, 3, OFFICE_INDEX]

# ============ ASSETS (Backgrounds & Schuchter Model) ============
def get_assets_dir():
    """Assets folder: next to the .exe when packaged, next to main in browser/iOS, else next to main.py."""
    if getattr(sys, "frozen", False):
        # Running as built app (.exe): assets next to the executable
        return os.path.join(os.path.dirname(sys.executable), "assets")
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "assets")

def load_image(path, convert_alpha=False):
    """Load a PNG/JPG; returns pygame Surface or None."""
    if not os.path.isfile(path):
        return None
    try:
        surf = pygame.image.load(path)
        if convert_alpha:
            return surf.convert_alpha()
        return surf.convert()
    except Exception:
        return None

class Assets:
    """Holds all optional images. Call load() once at startup."""
    def __init__(self):
        self.menu_bg = None
        self.office_bg = None
        self.camera_bg = None
        self.schuchter = None          # For doorways and camera feeds
        self.schuchter_jumpscare = None
        # Backgrounds for each camera room (room_0.png ... room_11.png)
        self.room_bgs = [None] * len(ROOM_NAMES)
        # Teacher sprites (so they always exist; load() may set them)
        self.spiess = None
        self.music_teacher = None
        self.gym_teacher = None
        self.religion_teacher = None

    def load(self):
        base = get_assets_dir()
        if not os.path.isdir(base):
            return  # No assets folder; all stay None
        self.menu_bg = load_image(os.path.join(base, "menu_bg.png"))
        self.office_bg = load_image(os.path.join(base, "office_bg.png"))
        self.camera_bg = load_image(os.path.join(base, "camera_bg.png"))
        self.schuchter = load_image(os.path.join(base, "schuchter.png"), convert_alpha=True)
        # Jumpscare images (use these exact names in assets folder): schuchter_jumpscare, principal_jumpscare, music_teacher_jumpscare, gym_teacher_jumpscare
        self.schuchter_jumpscare = load_image(os.path.join(base, "schuchter_jumpscare.png"), convert_alpha=True)
        for i in range(len(self.room_bgs)):
            self.room_bgs[i] = load_image(os.path.join(base, f"room_{i}.png"))
        # Optional: Spieß, Music Teacher and Gym Teacher sprites
        self.spiess = load_image(os.path.join(base, "spiess.png"), convert_alpha=True)
        self.music_teacher = load_image(os.path.join(base, "music_teacher.png"), convert_alpha=True)
        self.gym_teacher = load_image(os.path.join(base, "gym_teacher.png"), convert_alpha=True)
        self.religion_teacher = load_image(os.path.join(base, "religion_teacher.png"), convert_alpha=True)

    def scale_to_screen(self, surf, w, h):
        if surf is None or w <= 0 or h <= 0:
            return None
        return pygame.transform.smoothscale(surf, (w, h))

# ============ GAME STATE ============
class GameState:
    def __init__(self):
        self.screen = None
        self.clock = None
        self.font_large = None
        self.font_medium = None
        self.font_small = None
        self.assets = Assets()
        self.current_night = 1
        self.state = "menu"  # menu, office, camera, jumpscare, win, gameover
        self.time_seconds = 0  # 0 = 12:00 AM, 6*3600 = 6:00 AM
        self.power = 100
        self.right_door_closed = False
        self.right_light_on = False
        self.camera_up = False
        self.schuchter_room = 0  # starts in Classroom; follows SCHUCHTER_PATH to right door (7)
        self.schuchter_movement_timer = 0
        self.schuchter_aggro = 1.0  # movement speed increases each night
        self.jumpscare_timer = 0
        self.win_timer = 0
        self.game_over_message = ""
        # Music box (FNAF 2 style): keep wound or Principal gets out and kills you
        self.music_box = 100.0  # 0-100%; drains over time
        self.jumpscare_cause = "schuchter"  # "schuchter" or "principal"
        self.selected_cam = None  # which camera feed is selected (for music box wind)
        self.wind_button_held = False
        self.camera_page = 0  # 0 = cams 0-5, 1 = cams 6-11
        # Spieß (secondary attacker): drains power instead of killing you
        self.spiess_room = 2  # uses logical room indices (see SPIESS_PATH)
        self.spiess_movement_timer = 0
        self.spiess_aggro = 1.0
        self.spiess_camera_down_time = 0.0  # how long cameras have been down recently
        # Music Teacher (lethal): path follows MUSIC_TEACHER_PATH, active from Night 3
        self.music_teacher_room = 6
        self.music_teacher_movement_timer = 0
        self.music_teacher_aggro = 1.0
        self.music_teacher_hidden = False  # for invisibility chance on original 6 cameras
        # Gym Teacher (lethal): path follows GYM_TEACHER_PATH, active from Night 3
        self.gym_teacher_room = 7
        self.gym_teacher_movement_timer = 0
        self.gym_teacher_aggro = 1.0
        # Religion Teacher (friendly): path follows RELIGION_TEACHER_PATH, refills power when reaching office
        self.religion_teacher_room = 4
        self.religion_teacher_movement_timer = 0
        self.religion_teacher_aggro = 1.0

# ============ INIT ============
def init_pygame():
    pygame.init()
    try:
        pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
    except Exception:
        pass  # No sound; game still runs
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("Fünf Nights at Schuchters")
    try:
        font_large = pygame.font.Font(None, 72)
        font_medium = pygame.font.Font(None, 36)
        font_small = pygame.font.Font(None, 24)
    except Exception:
        font_large = pygame.font.SysFont("arial", 48)
        font_medium = pygame.font.SysFont("arial", 24)
        font_small = pygame.font.SysFont("arial", 18)
    return screen, font_large, font_medium, font_small

# ============ TIME ============
def get_time_string(seconds):
    """Convert seconds (0 = 12 AM) to display time. 6 hours = 6 AM."""
    total_minutes = int(seconds / 60)
    hour = (12 + total_minutes // 60) % 12
    if hour == 0:
        hour = 12
    minute = total_minutes % 60
    am_pm = "AM" if (total_minutes // 60) < 6 else "AM"
    return f"{hour}:{minute:02d} AM"

def is_night_over(seconds):
    return seconds >= 6 * 3600  # 6 AM

# ============ SCHUCHTER AI ============
# She only enters from the RIGHT door (7). If door is closed when she arrives, she returns to room 0.
def update_schuchter(gs):
    gs.schuchter_movement_timer += 1
    # Movement gets faster and more aggressive each night
    base_interval = 750
    difficulty_reduction = (gs.current_night - 1) * 70
    # schuchter_aggro further speeds things up on later nights
    move_interval = max(220, int((base_interval - difficulty_reduction) / gs.schuchter_aggro))
    if gs.schuchter_movement_timer < move_interval:
        return
    gs.schuchter_movement_timer = 0

    current = gs.schuchter_room
    if current == OFFICE_INDEX:
        return  # already in office (jumpscare already triggered)
    if current == RIGHT_DOOR_INDEX:
        # At RIGHT door: if open she enters; if closed she goes back to start
        if not gs.right_door_closed:
            gs.schuchter_room = OFFICE_INDEX
            gs.state = "jumpscare"
            gs.jumpscare_cause = "schuchter"
            gs.game_over_message = "Schuchter got you!"
        else:
            gs.schuchter_room = 0  # return to 1A Classroom and try again
        return
    # Move to next room in fixed path (0 -> 1 -> 2 -> 3 -> 4 -> 5 -> 7)
    idx = SCHUCHTER_PATH.index(current)
    if idx + 1 < len(SCHUCHTER_PATH):
        gs.schuchter_room = SCHUCHTER_PATH[idx + 1]

# ============ SPIESS AI ============
# Spieß starts in Cafeteria (2), moves through East Hallway (1) into the Office (8).
# If she reaches the office, she "attacks" by draining power instead of causing a game over.
def update_spiess(gs, dt):
    # Track how long cameras have been down; Spieß moves faster if you ignore cameras
    if gs.camera_up:
        # Cool down faster when watching cameras
        gs.spiess_camera_down_time = max(0.0, gs.spiess_camera_down_time - dt * 2.0)
    else:
        gs.spiess_camera_down_time += dt

    # Aggression scales with how long cameras are down (capped to keep nights survivable)
    gs.spiess_aggro = 1.0 + min(2.0, gs.spiess_camera_down_time / 15.0)

    gs.spiess_movement_timer += 1
    # Base interval is fairly slow and speeds up on later nights and with aggression
    base_interval = 900  # ~15 seconds on Night 1
    night_factor = (gs.current_night - 1) * 60
    move_interval = max(300, int((base_interval - night_factor) / gs.spiess_aggro))
    if gs.spiess_movement_timer < move_interval:
        return
    gs.spiess_movement_timer = 0

    current = gs.spiess_room
    # When Spieß reaches the office, she drains power and returns to Cafeteria
    if current == OFFICE_INDEX:
        # Drain 5% power but never below 0
        gs.power = max(0.0, gs.power - 5.0)
        # After attacking, she calms down and returns to Cafeteria
        gs.spiess_room = 2
        gs.spiess_camera_down_time = 0.0
        return
    # Otherwise follow SPIESS_PATH (2 -> 1 -> 8)
    if current in SPIESS_PATH:
        idx = SPIESS_PATH.index(current)
        if idx + 1 < len(SPIESS_PATH):
            gs.spiess_room = SPIESS_PATH[idx + 1]

# ============ MUSIC TEACHER AI ============
# Music Teacher: aggressive, partially invisible on original 6 cameras.
def update_music_teacher(gs, dt):
    # Only becomes active starting on Night 3, but is always visible on cameras beforehand
    if gs.current_night < 3:
        return

    gs.music_teacher_movement_timer += 1
    # More aggressive than Schuchter: moves faster and speeds up with night
    base_interval = 800
    night_factor = (gs.current_night - 1) * 80
    move_interval = max(250, int((base_interval - night_factor) / gs.music_teacher_aggro))
    if gs.music_teacher_movement_timer < move_interval:
        return
    gs.music_teacher_movement_timer = 0

    current = gs.music_teacher_room
    # Office: lethal attack
    if current == OFFICE_INDEX:
        gs.state = "jumpscare"
        gs.jumpscare_cause = "music"
        gs.game_over_message = "The Music Teacher caught you!"
        return

    # At right door: if open, enter and attack; if closed, go back to Music Class
    if current == RIGHT_DOOR_INDEX:
        if not gs.right_door_closed:
            gs.music_teacher_room = OFFICE_INDEX
            gs.state = "jumpscare"
            gs.jumpscare_cause = "music"
            gs.game_over_message = "The Music Teacher caught you!"
        else:
            gs.music_teacher_room = 6  # return to Music Class
        return

    # Follow defined path
    if current in MUSIC_TEACHER_PATH:
        idx = MUSIC_TEACHER_PATH.index(current)
        if idx + 1 < len(MUSIC_TEACHER_PATH):
            next_room = MUSIC_TEACHER_PATH[idx + 1]
            gs.music_teacher_room = next_room
            # Invisibility only applies on the original 6 camera rooms (0-5)
            if next_room < 6:
                # Base 10% chance, +5% per night
                chance = min(0.9, 0.10 + 0.05 * (gs.current_night - 1))
                gs.music_teacher_hidden = (random.random() < chance)
            else:
                gs.music_teacher_hidden = False

# ============ GYM TEACHER AI ============
# Gym Teacher: becomes more aggressive when the cameras are on.
def update_gym_teacher(gs, dt):
    # Only becomes active starting on Night 3, but is always visible on cameras beforehand
    if gs.current_night < 3:
        return

    # Cameras on increase aggression
    if gs.camera_up:
        gs.gym_teacher_aggro = min(3.0, gs.gym_teacher_aggro + dt * 0.4)
    else:
        gs.gym_teacher_aggro = max(1.0, gs.gym_teacher_aggro - dt * 0.2)

    gs.gym_teacher_movement_timer += 1
    base_interval = 900
    night_factor = (gs.current_night - 1) * 70
    move_interval = max(260, int((base_interval - night_factor) / gs.gym_teacher_aggro))
    if gs.gym_teacher_movement_timer < move_interval:
        return
    gs.gym_teacher_movement_timer = 0

    current = gs.gym_teacher_room
    # Office: lethal attack
    if current == OFFICE_INDEX:
        gs.state = "jumpscare"
        gs.jumpscare_cause = "gym"
        gs.game_over_message = "The Gym Teacher caught you!"
        return

    # At right door: if open, enter and attack; if closed, go back to Gym
    if current == RIGHT_DOOR_INDEX:
        if not gs.right_door_closed:
            gs.gym_teacher_room = OFFICE_INDEX
            gs.state = "jumpscare"
            gs.jumpscare_cause = "gym"
            gs.game_over_message = "The Gym Teacher caught you!"
        else:
            gs.gym_teacher_room = 7  # return to Gym
        return

    # Follow defined path
    if current in GYM_TEACHER_PATH:
        idx = GYM_TEACHER_PATH.index(current)
        if idx + 1 < len(GYM_TEACHER_PATH):
            gs.gym_teacher_room = GYM_TEACHER_PATH[idx + 1]

# ============ RELIGION TEACHER AI ============
# Religion Teacher: starts in Teachers' Lounge, reaches office and refills power (no jumpscare), then returns.
def update_religion_teacher(gs, dt):
    gs.religion_teacher_movement_timer += 1
    base_interval = 1000
    night_factor = (gs.current_night - 1) * 50
    move_interval = max(350, int((base_interval - night_factor) / gs.religion_teacher_aggro))
    if gs.religion_teacher_movement_timer < move_interval:
        return
    gs.religion_teacher_movement_timer = 0

    current = gs.religion_teacher_room
    if current == OFFICE_INDEX:
        # Refill power completely, then return to Teachers' Lounge
        gs.power = min(100.0, gs.power + 100.0)
        gs.religion_teacher_room = 4
        return

    if current in RELIGION_TEACHER_PATH:
        idx = RELIGION_TEACHER_PATH.index(current)
        if idx + 1 < len(RELIGION_TEACHER_PATH):
            gs.religion_teacher_room = RELIGION_TEACHER_PATH[idx + 1]

# ============ DRAWING ============
def draw_rect_alpha(surface, color, rect, alpha=180):
    if rect.width <= 0 or rect.height <= 0:
        return
    s = pygame.Surface((rect.width, rect.height))
    s.set_alpha(alpha)
    s.fill(color)
    surface.blit(s, rect)

def draw_menu(gs):
    if gs.assets.menu_bg is not None:
        bg = gs.assets.scale_to_screen(gs.assets.menu_bg, WIDTH, HEIGHT)
        if bg:
            gs.screen.blit(bg, (0, 0))
        draw_rect_alpha(gs.screen, BLACK, pygame.Rect(0, 0, WIDTH, HEIGHT), 140)
    else:
        gs.screen.fill(BLACK)
    title = gs.font_large.render("FÜNF NIGHTS AT SCHUCHTERS", True, AMBER)
    tr = title.get_rect(center=(WIDTH // 2, HEIGHT // 4))
    gs.screen.blit(title, tr)
    sub = gs.font_medium.render("Survive until 6 AM. Close the door. Wind the music box in Principal's Office!", True, LIGHT_GRAY)
    sr = sub.get_rect(center=(WIDTH // 2, HEIGHT // 4 + 60))
    gs.screen.blit(sub, sr)

    y = HEIGHT // 2
    options = [
        ("Start Night 1", "start1"),
        ("Start Night 2", "start2"),
        ("Start Night 3", "start3"),
        ("Start Night 4", "start4"),
        ("Start Night 5 (Hard)", "start5"),
        ("STORY-MODE (IN DEVELOPMENT)", "story"),
        ("Quit", "quit"),
    ]
    for i, (text, _) in enumerate(options):
        color = WHITE if (HEIGHT // 2 + i * 45 <= pygame.mouse.get_pos()[1] <= HEIGHT // 2 + i * 45 + 36) else LIGHT_GRAY
        t = gs.font_medium.render(text, True, color)
        tr = t.get_rect(center=(WIDTH // 2, y + i * 45))
        gs.screen.blit(t, tr)

def draw_office(gs):
    # Office background
    if gs.assets.office_bg is not None:
        bg = gs.assets.scale_to_screen(gs.assets.office_bg, WIDTH, HEIGHT)
        if bg:
            gs.screen.blit(bg, (0, 0))
    else:
        gs.screen.fill(DARK_GRAY)
    # Desk (drawn on top if no bg, or as overlay)
    if gs.assets.office_bg is None:
        pygame.draw.rect(gs.screen, GRAY, (0, HEIGHT - 180, WIDTH, 180))
    pygame.draw.line(gs.screen, LIGHT_GRAY, (0, HEIGHT - 180), (WIDTH, HEIGHT - 180), 2)

    door_height = HEIGHT - 180
    right_door_x = WIDTH - 80
    # Single door (right side)
    if gs.right_door_closed:
        pygame.draw.rect(gs.screen, DARK_RED, (right_door_x, 0, WIDTH - right_door_x, door_height))
        pygame.draw.rect(gs.screen, RED, (right_door_x + 5, 5, WIDTH - right_door_x - 10, door_height - 10), 2)
    else:
        pygame.draw.rect(gs.screen, (40, 40, 50), (right_door_x, 0, WIDTH - right_door_x, door_height))
        pygame.draw.line(gs.screen, GRAY, (right_door_x, 0), (right_door_x, door_height), 2)

    # Light: only works when door is open; show whoever is at the right door (Schuchter, Music Teacher, Gym Teacher)
    if not gs.right_door_closed:
        if gs.right_light_on:
            draw_rect_alpha(gs.screen, (90, 90, 70), pygame.Rect(right_door_x - 220, 0, 220, door_height), 120)
        # Build list of who is at the right door (order: Schuchter, Music, Gym for consistent layout)
        at_right_door = []
        if gs.schuchter_room == RIGHT_DOOR_INDEX:
            at_right_door.append(("schuchter", gs.assets.schuchter, (60, 50, 80), 180, 400))
        if hasattr(gs, "music_teacher_room") and gs.music_teacher_room == RIGHT_DOOR_INDEX:
            at_right_door.append(("music", gs.assets.music_teacher, (180, 120, 80), 100, 280))
        if hasattr(gs, "gym_teacher_room") and gs.gym_teacher_room == RIGHT_DOOR_INDEX:
            at_right_door.append(("gym", gs.assets.gym_teacher, (180, 80, 80), 100, 280))
        if at_right_door:
            n = len(at_right_door)
            lit_width = 220
            spacing = 8
            slot_w = (lit_width - (n - 1) * spacing) // n if n else 100
            slot_w = max(50, min(slot_w, 180))
            total_w = n * slot_w + (n - 1) * spacing
            start_x = right_door_x - total_w - 10
            for i, (name, surf, color, _, h) in enumerate(at_right_door):
                x = start_x + i * (slot_w + spacing)
                sh = min(h, door_height)
                w = slot_w
                if gs.right_light_on:
                    if surf is not None and surf.get_width() > 0 and surf.get_height() > 0:
                        spr = pygame.transform.smoothscale(surf, (w, sh))
                        gs.screen.blit(spr, (x, door_height - sh))
                    else:
                        pygame.draw.rect(gs.screen, color, (x, door_height - sh, w, sh))
                        label = gs.font_small.render("MUSIC" if name == "music" else "GYM" if name == "gym" else "SCHUCHTER", True, WHITE)
                        gs.screen.blit(label, (x + w//2 - label.get_width()//2, door_height - sh + 10))
                else:
                    draw_rect_alpha(gs.screen, (40, 35, 50), pygame.Rect(x, door_height - sh, w, sh), 80)

    # Camera tablet (button)
    tablet_rect = pygame.Rect(WIDTH // 2 - 80, HEIGHT - 160, 160, 60)
    color = CAMERA_GREEN if not gs.camera_up else AMBER
    pygame.draw.rect(gs.screen, color, tablet_rect)
    pygame.draw.rect(gs.screen, WHITE, tablet_rect, 2)
    txt = gs.font_small.render("CAMERAS" if not gs.camera_up else "DOWN", True, WHITE)
    gs.screen.blit(txt, (tablet_rect.centerx - txt.get_width() // 2, tablet_rect.centery - txt.get_height() // 2))

    # Single door: DOOR and LIGHT buttons (right side)
    right_btn = pygame.Rect(WIDTH - 220, HEIGHT - 100, 100, 50)
    rlight_btn = pygame.Rect(WIDTH - 330, HEIGHT - 100, 90, 50)
    pygame.draw.rect(gs.screen, RED if gs.right_door_closed else GRAY, right_btn)
    pygame.draw.rect(gs.screen, AMBER if gs.right_light_on else GRAY, rlight_btn)
    gs.screen.blit(gs.font_small.render("DOOR", True, WHITE), (right_btn.x + 22, right_btn.y + 15))
    gs.screen.blit(gs.font_small.render("LIGHT", True, BLACK if gs.right_light_on else WHITE), (rlight_btn.x + 15, rlight_btn.y + 15))

    # HUD: Time, Power, Night, Music Box
    time_str = get_time_string(gs.time_seconds)
    gs.screen.blit(gs.font_medium.render(time_str, True, AMBER), (WIDTH // 2 - 60, 10))
    gs.screen.blit(gs.font_small.render(f"Night {gs.current_night}", True, LIGHT_GRAY), (WIDTH - 120, 10))
    # Power bar
    pygame.draw.rect(gs.screen, GRAY, (10, 10, 150, 25))
    pygame.draw.rect(gs.screen, GREEN if gs.power > 25 else RED, (10, 10, 150 * gs.power / 100, 25))
    pygame.draw.rect(gs.screen, WHITE, (10, 10, 150, 25), 1)
    gs.screen.blit(gs.font_small.render(f"POWER {int(gs.power)}%", True, WHITE), (15, 12))
    # Music box bar (Principal's Office - keep wound!)
    pygame.draw.rect(gs.screen, GRAY, (10, 42, 150, 20))
    mb_color = GREEN if gs.music_box > 40 else (AMBER if gs.music_box > 15 else RED)
    pygame.draw.rect(gs.screen, mb_color, (10, 42, 150 * gs.music_box / 100, 20))
    pygame.draw.rect(gs.screen, WHITE, (10, 42, 150, 20), 1)
    gs.screen.blit(gs.font_small.render(f"MUSIC BOX {int(gs.music_box)}%", True, WHITE), (15, 43))

def get_camera_feed_rects(gs):
    """Return list of 6 Rects for camera feeds (for click detection)."""
    margin = 20
    bw = (WIDTH - margin * 4) // 3
    bh = (HEIGHT - 120 - margin * 3) // 2
    rects = []
    for i in range(6):
        row, col = i // 3, i % 3
        x = margin + col * (bw + margin)
        y = margin + row * (bh + margin)
        rects.append(pygame.Rect(x, y, bw, bh))
    return rects

def get_wind_button_rect(gs):
    """Wind Music Box button: only when Principal's Office (cam 5) is selected."""
    if gs.selected_cam != 5:
        return None
    return pygame.Rect(WIDTH // 2 - 80, HEIGHT - 110, 160, 35)

def draw_camera(gs):
    if gs.assets.camera_bg is not None:
        bg = gs.assets.scale_to_screen(gs.assets.camera_bg, WIDTH, HEIGHT)
        if bg:
            gs.screen.blit(bg, (0, 0))
    else:
        gs.screen.fill(CAMERA_GREEN)
    margin = 20
    bw = (WIDTH - margin * 4) // 3
    bh = (HEIGHT - 120 - margin * 3) // 2
    feed_rects = get_camera_feed_rects(gs)
    cams_per_page = 6
    total_cams = len(ROOM_NAMES)
    max_page = max(0, (total_cams - 1) // cams_per_page)
    gs.camera_page = max(0, min(gs.camera_page, max_page))

    for slot in range(cams_per_page):
        cam_idx = gs.camera_page * cams_per_page + slot
        if cam_idx >= total_cams:
            continue
        r = feed_rects[slot]
        if gs.assets.room_bgs[cam_idx] is not None:
            room_img = pygame.transform.smoothscale(gs.assets.room_bgs[cam_idx], (bw, bh))
            gs.screen.blit(room_img, r)
        else:
            pygame.draw.rect(gs.screen, BLACK, r)
        # Highlight selected feed
        if gs.selected_cam == cam_idx:
            pygame.draw.rect(gs.screen, AMBER, r, 4)
        else:
            pygame.draw.rect(gs.screen, LIGHT_GRAY, r, 2)
        name = gs.font_small.render(ROOM_NAMES[cam_idx], True, AMBER)
        gs.screen.blit(name, (r.x + 5, r.y + 5))
        # Collect teachers in this room (max 2 shown; each gets a separate slot)
        teachers_in_room = []
        if gs.schuchter_room == cam_idx:
            teachers_in_room.append(("schuchter", gs.assets.schuchter, (150, 80, 120), "SCHUCHTER", 120, "medium"))
        if hasattr(gs, "spiess_room") and gs.spiess_room == cam_idx:
            teachers_in_room.append(("spiess", gs.assets.spiess, (80, 140, 180), "SPIESS", 110, "small"))
        if hasattr(gs, "music_teacher_room") and gs.music_teacher_room == cam_idx:
            if not (cam_idx < 6 and gs.music_teacher_hidden):
                teachers_in_room.append(("music", gs.assets.music_teacher, (180, 120, 80), "MUSIC", 110, "small"))
        if hasattr(gs, "gym_teacher_room") and gs.gym_teacher_room == cam_idx:
            teachers_in_room.append(("gym", gs.assets.gym_teacher, (180, 80, 80), "GYM", 110, "small"))
        if hasattr(gs, "religion_teacher_room") and gs.religion_teacher_room == cam_idx:
            teachers_in_room.append(("religion", gs.assets.religion_teacher, (100, 120, 60), "RELIGION", 110, "small"))
        # Only 2 teachers per camera feed: assign teacher_slot 0 (left) and 1 (right)
        max_teachers_per_feed = 2
        for teacher_slot in range(min(max_teachers_per_feed, len(teachers_in_room))):
            name_key, asset, color, label, size_limit, font_size = teachers_in_room[teacher_slot]
            if teacher_slot == 0:
                slot_center_x = r.x + bw // 4
            else:
                slot_center_x = r.x + 3 * bw // 4
            slot_center_y = r.centery
            size = min(size_limit, max(1, bw // 2), max(1, bh // 2))
            pos_x = slot_center_x - size // 2
            pos_y = slot_center_y - size // 2
            # Always draw a visible fallback (colored circle + label) so teachers are never invisible
            radius = min(40, max(20, size // 2 - 2))
            pygame.draw.circle(gs.screen, color, (slot_center_x, slot_center_y), radius)
            pygame.draw.circle(gs.screen, WHITE, (slot_center_x, slot_center_y), radius, 2)
            font = gs.font_medium if font_size == "medium" else gs.font_small
            rendered = font.render(label, True, WHITE)
            gs.screen.blit(rendered, (slot_center_x - rendered.get_width() // 2, slot_center_y - radius - rendered.get_height() - 4))
            # If we have a valid sprite, draw it on top (so custom images show when they work)
            can_use_sprite = (asset is not None and hasattr(asset, "get_width") and
                             asset.get_width() > 0 and asset.get_height() > 0 and bw > 0 and bh > 0)
            if can_use_sprite:
                spr = pygame.transform.smoothscale(asset, (size, size))
                gs.screen.blit(spr, (pos_x, pos_y))

    # Wind Music Box button (only when Principal's Office is selected)
    if gs.selected_cam == 5:
        wind_rect = get_wind_button_rect(gs)
        pygame.draw.rect(gs.screen, GREEN if gs.wind_button_held else CAMERA_GREEN, wind_rect)
        pygame.draw.rect(gs.screen, WHITE, wind_rect, 2)
        gs.screen.blit(gs.font_small.render("HOLD TO WIND MUSIC BOX", True, WHITE), (wind_rect.centerx - 75, wind_rect.centery - 8))

    # Close tablet button
    close_rect = pygame.Rect(WIDTH // 2 - 60, HEIGHT - 70, 120, 40)
    pygame.draw.rect(gs.screen, RED, close_rect)
    gs.screen.blit(gs.font_small.render("PUT DOWN", True, WHITE), (close_rect.centerx - 45, close_rect.centery - 10))

    # Camera page controls
    page_text = gs.font_small.render(f"CAM PAGE {gs.camera_page + 1}", True, WHITE)
    gs.screen.blit(page_text, (WIDTH // 2 - page_text.get_width() // 2, HEIGHT - 110))
    prev_rect = pygame.Rect(WIDTH // 2 - 170, HEIGHT - 115, 60, 30)
    next_rect = pygame.Rect(WIDTH // 2 + 110, HEIGHT - 115, 60, 30)
    pygame.draw.rect(gs.screen, GRAY if gs.camera_page > 0 else DARK_GRAY, prev_rect)
    pygame.draw.rect(gs.screen, GRAY if (gs.camera_page + 1) * cams_per_page < len(ROOM_NAMES) else DARK_GRAY, next_rect)
    gs.screen.blit(gs.font_small.render("<", True, WHITE), (prev_rect.centerx - 5, prev_rect.centery - 8))
    gs.screen.blit(gs.font_small.render(">", True, WHITE), (next_rect.centerx - 5, next_rect.centery - 8))

    # Time and music box hint
    gs.screen.blit(gs.font_small.render(get_time_string(gs.time_seconds), True, AMBER), (WIDTH - 120, HEIGHT - 60))
    gs.screen.blit(gs.font_small.render(f"Music box: {int(gs.music_box)}%", True, AMBER if gs.music_box > 30 else RED), (10, HEIGHT - 60))

def draw_jumpscare(gs):
    gs.jumpscare_timer += 1
    gs.screen.fill(BLACK)
    if gs.jumpscare_timer < 30:
        gs.screen.fill((200, 50, 50))
    if gs.assets.schuchter_jumpscare is not None and gs.jumpscare_cause == "schuchter":
        img = gs.assets.scale_to_screen(gs.assets.schuchter_jumpscare, WIDTH, HEIGHT)
        if img:
            gs.screen.blit(img, (0, 0))
    # Text overlay: different for Schuchter vs Principal
    if gs.jumpscare_cause == "principal":
        text = gs.font_large.render("THE PRINCIPAL GOT YOU!", True, RED)
    else:
        text = gs.font_large.render("HANDY HER!", True, RED)
    gs.screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 30))
    msg = gs.font_medium.render(gs.game_over_message, True, WHITE)
    gs.screen.blit(msg, (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2 - 40))
    if gs.assets.schuchter_jumpscare is None:
        pygame.draw.ellipse(gs.screen, (80, 60, 70), (WIDTH // 2 - 100, HEIGHT // 2 + 40, 200, 220))
        pygame.draw.circle(gs.screen, RED, (WIDTH // 2 - 40, HEIGHT // 2 + 100), 25)
        pygame.draw.circle(gs.screen, RED, (WIDTH // 2 + 40, HEIGHT // 2 + 100), 25)
        pygame.draw.arc(gs.screen, RED, (WIDTH // 2 - 50, HEIGHT // 2 + 160, 100, 60), math.pi, 2 * math.pi, 5)
    if gs.jumpscare_timer > 120:
        gs.screen.blit(gs.font_medium.render("Click to return to menu", True, LIGHT_GRAY), (WIDTH // 2 - 120, HEIGHT - 50))

def draw_win(gs):
    gs.screen.fill((20, 50, 30))
    gs.win_timer += 1
    text = gs.font_large.render("6 AM - YOU SURVIVED!", True, GREEN)
    gs.screen.blit(text, (WIDTH // 2 - text.get_width() // 2, HEIGHT // 2 - 60))
    sub = gs.font_medium.render(f"Night {gs.current_night} complete. Schuchter didn't get you!", True, LIGHT_GRAY)
    gs.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, HEIGHT // 2))
    if gs.win_timer > 90:
        gs.screen.blit(gs.font_medium.render("Click to continue", True, AMBER), (WIDTH // 2 - 80, HEIGHT // 2 + 60))

# ============ INPUT ============
def handle_office_click(gs, pos):
    tablet_rect = pygame.Rect(WIDTH // 2 - 80, HEIGHT - 160, 160, 60)
    if tablet_rect.collidepoint(pos):
        gs.camera_up = True
        return
    right_btn = pygame.Rect(WIDTH - 220, HEIGHT - 100, 100, 50)
    rlight_btn = pygame.Rect(WIDTH - 330, HEIGHT - 100, 90, 50)
    if right_btn.collidepoint(pos):
        gs.right_door_closed = not gs.right_door_closed
        return
    if rlight_btn.collidepoint(pos):
        gs.right_light_on = not gs.right_light_on
        return

def handle_camera_click(gs, pos):
    close_rect = pygame.Rect(WIDTH // 2 - 60, HEIGHT - 70, 120, 40)
    if close_rect.collidepoint(pos):
        gs.camera_up = False
        return
    # Camera page controls
    cams_per_page = 6
    total_cams = len(ROOM_NAMES)
    max_page = max(0, (total_cams - 1) // cams_per_page)
    prev_rect = pygame.Rect(WIDTH // 2 - 170, HEIGHT - 115, 60, 30)
    next_rect = pygame.Rect(WIDTH // 2 + 110, HEIGHT - 115, 60, 30)
    if prev_rect.collidepoint(pos) and gs.camera_page > 0:
        gs.camera_page -= 1
        return
    if next_rect.collidepoint(pos) and (gs.camera_page + 1) * cams_per_page < total_cams:
        gs.camera_page += 1
        return

    # Click on a camera feed to select it (for music box winding)
    feed_rects = get_camera_feed_rects(gs)
    for slot, r in enumerate(feed_rects):
        if r.collidepoint(pos):
            cam_idx = gs.camera_page * cams_per_page + slot
            if cam_idx < total_cams:
                gs.selected_cam = cam_idx
            return
    # Click on Wind Music Box button (when Principal's Office is selected)
    wind_rect = get_wind_button_rect(gs)
    if wind_rect and wind_rect.collidepoint(pos):
        gs.wind_button_held = True
        return

# ============ GAME LOOP ============
def start_night(gs, night):
    gs.current_night = night
    gs.state = "office"
    gs.time_seconds = 0
    # Less starting power each night
    gs.power = max(30, 100)
    gs.right_door_closed = False
    gs.right_light_on = False
    gs.camera_up = False
    gs.schuchter_room = 0
    gs.schuchter_movement_timer = 0
    # Schuchter becomes more aggressive each night (used to speed up movement)
    gs.schuchter_aggro = 1.0 + 0.35 * (night - 1)
    gs.jumpscare_timer = 0
    gs.win_timer = 0
    # Music box starts slightly lower and drains faster on later nights
    gs.music_box = max(10.0, 100.0 - night * 10)
    gs.jumpscare_cause = "schuchter"
    gs.selected_cam = None
    gs.wind_button_held = False
    gs.camera_page = 0
    # Reset Spieß for the new night
    gs.spiess_room = 2
    gs.spiess_movement_timer = 0
    gs.spiess_aggro = 1.0
    gs.spiess_camera_down_time = 0.0
    # Reset Music Teacher and Gym Teacher positions (they become active from Night 3)
    gs.music_teacher_room = 6
    gs.music_teacher_movement_timer = 0
    gs.music_teacher_aggro = 1.0
    gs.music_teacher_hidden = False
    gs.gym_teacher_room = 7
    gs.gym_teacher_movement_timer = 0
    gs.gym_teacher_aggro = 1.0
    # Reset Religion Teacher (starts in Teachers' Lounge)
    gs.religion_teacher_room = 4
    gs.religion_teacher_movement_timer = 0
    gs.religion_teacher_aggro = 1.0

async def run_game():
    screen, font_large, font_medium, font_small = init_pygame()
    clock = pygame.time.Clock()
    gs = GameState()
    gs.screen = screen
    gs.clock = clock
    gs.font_large = font_large
    gs.font_medium = font_medium
    gs.font_small = font_small
    gs.assets.load()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        await asyncio.sleep(0)  # Yield for browser/iOS (Pygbag); no-op on desktop

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.VIDEORESIZE:
                global WIDTH, HEIGHT
                WIDTH = max(320, event.w)
                HEIGHT = max(240, event.h)
                screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
                gs.screen = screen
            if event.type == pygame.MOUSEBUTTONUP:
                gs.wind_button_held = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                if gs.state == "menu":
                    y = HEIGHT // 2
                    for i, (_, action) in enumerate([("Start Night 1", "start1"), ("Start Night 2", "start2"), ("Start Night 3", "start3"), ("Start Night 4", "start4"), ("Start Night 5 (Hard)", "start5"), ("STORY-MODE (IN DEVELOPMENT)", "story"), ("Quit", "quit")]):
                        if y + i * 45 - 18 <= pos[1] <= y + i * 45 + 18:
                            if action == "quit":
                                running = False
                            elif action == "story":
                                pass  # In development - no action
                            else:
                                night = int(action.replace("start", ""))
                                start_night(gs, night)
                            break
                elif gs.state == "office":
                    handle_office_click(gs, pos)
                elif gs.state == "camera":
                    handle_camera_click(gs, pos)
                elif gs.state == "jumpscare" and gs.jumpscare_timer > 120:
                    gs.state = "menu"
                elif gs.state == "win" and gs.win_timer > 90:
                    gs.state = "menu"

        # Office/camera: same "night" logic (time, power, music box, Schuchter) whether tablet is up or down
        if gs.state in ("office", "camera"):
            # 6 in-game hours (12AM–6AM) in ~2 real minutes (shorter nights)
            # 21600 in-game seconds / 120 real seconds = 180 in-game seconds per real second
            gs.time_seconds += dt * 180
            if is_night_over(gs.time_seconds):
                gs.state = "win"
                gs.win_timer = 0
            else:
                # Power usage: slow drain so nights are survivable
                drain = 0.012  # base idle
                if gs.right_door_closed:
                    drain += 0.18
                if gs.right_light_on:
                    drain += 0.08
                if gs.camera_up:
                    drain += 0.06
                drain *= (1.0 + 0.08 * (gs.current_night - 1))
                gs.power = max(0, gs.power - drain * dt)
                if gs.power <= 0:
                    gs.right_door_closed = False
                    gs.right_light_on = False
                    gs.camera_up = False
                # Music box: slower drain; wind from Principal's Office (cam 5)
                if gs.wind_button_held and gs.selected_cam == 5 and gs.camera_up:
                    gs.music_box = min(100.0, gs.music_box + 20.0 * dt)
                else:
                    # Faster drain on higher nights, but tuned to remain survivable
                    music_box_drain = 2.2 * (1.0 + 0.15 * (gs.current_night - 1))
                    gs.music_box = max(0.0, gs.music_box - music_box_drain * dt)
                if gs.music_box <= 0:
                    gs.state = "jumpscare"
                    gs.jumpscare_cause = "principal"
                    gs.game_over_message = "The Principal got you! You didn't wind the music box!"
                # Update all attackers
                update_spiess(gs, dt)
                update_music_teacher(gs, dt)
                update_gym_teacher(gs, dt)
                update_religion_teacher(gs, dt)
                update_schuchter(gs)
            if gs.camera_up:
                gs.state = "camera"
            elif gs.state == "camera":
                gs.state = "office"

        # Draw
        if gs.state == "menu":
            draw_menu(gs)
        elif gs.state == "office":
            draw_office(gs)
        elif gs.state == "camera":
            draw_camera(gs)
        elif gs.state == "jumpscare":
            draw_jumpscare(gs)
        elif gs.state == "win":
            draw_win(gs)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    try:
        asyncio.run(run_game())
    except Exception as e:
        traceback.print_exc()
        print("\nError:", e)
        if sys.platform == "win32":
            try:
                input("Press Enter to close...")
            except Exception:
                pass
        sys.exit(1)
