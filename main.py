import os
import json
import pygame
import sys
import random
import math
from pathfinding.core.grid import Grid as PathGrid
from pathfinding.finder.a_star import AStarFinder


pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
pygame.mixer.init()

# --- PER-DEVICE HIGH SCORE STORAGE ---
def get_save_file_path():
    if os.name == "nt":
        base_folder = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    else:
        base_folder = os.path.expanduser("~")
    save_dir = os.path.join(base_folder, "RN_dunGeon")
    os.makedirs(save_dir, exist_ok=True)
    return os.path.join(save_dir, "highscores.json")

SAVE_FILE_PATH = get_save_file_path()

def load_high_scores():
    default_scores = {"EASY": 0, "MEDIUM": 0, "HARD": 0, "HELL": 0}
    if os.path.exists(SAVE_FILE_PATH):
        try:
            with open(SAVE_FILE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                for key in default_scores:
                    if key in data and isinstance(data[key], int):
                        default_scores[key] = data[key]
        except (json.JSONDecodeError, OSError):
            pass
    return default_scores

def save_high_scores(scores_dict):
    try:
        with open(SAVE_FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(scores_dict, f, indent=2)
    except OSError as e:
        print(f"Warning: Could not save high scores: {e}")

high_scores = load_high_scores()

# --- AUDIO CONFIGURATION ---
# --- AUDIO CONFIGURATION ---
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

BG_MUSIC_FILE = os.path.join(BASE_DIR, "Music", "BG_Music.mp3")
FOOTSTEP_SOUND_FILE = os.path.join(BASE_DIR, "Music", "Footsteps(Edited).ogg")
CHASER_NEAR_SOUND_FILE = os.path.join(BASE_DIR, "Music", "Chaser_Nearby(Edited).ogg")

CHASER_ALERT_RADIUS = 8

footstep_channel = pygame.mixer.Channel(0)
chaser_channel = pygame.mixer.Channel(1)

try:
    pygame.mixer.music.load(BG_MUSIC_FILE)
    pygame.mixer.music.set_volume(0.4)
    pygame.mixer.music.play(-1)
except pygame.error as e:
    print(f"Warning: Could not load {BG_MUSIC_FILE}: {e}")

footstep_sound = None
chaser_near_sound = None

try:
    footstep_sound = pygame.mixer.Sound(FOOTSTEP_SOUND_FILE)
    footstep_sound.set_volume(0.7)
except pygame.error as e:
    print(f"Warning: Could not load {FOOTSTEP_SOUND_FILE}: {e}")

try:
    chaser_near_sound = pygame.mixer.Sound(CHASER_NEAR_SOUND_FILE)
    chaser_near_sound.set_volume(0.8)
except pygame.error as e:
    print(f"Warning: Could not load {CHASER_NEAR_SOUND_FILE}: {e}")

# --- GRID AND WINDOW SETUP ---
TILE_SIZE = 12
GRID_WIDTH = 81
GRID_HEIGHT = 51
UI_HEIGHT = 80
WINDOW_WIDTH = GRID_WIDTH * TILE_SIZE
WINDOW_HEIGHT = (GRID_HEIGHT * TILE_SIZE) + UI_HEIGHT

screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("RN dunGeon")
clock = pygame.time.Clock()

pygame.font.init()
game_font = pygame.font.SysFont("Arial", 24)
small_font = pygame.font.SysFont("Arial", 20)
menu_font = pygame.font.SysFont("Arial", 26, bold=True)
banner_font = pygame.font.SysFont("Arial", 52, bold=True)

# --- COLOR PALETTE ---
COLOR_BG = (15, 16, 17)
COLOR_UI_BG = (28, 30, 32)
COLOR_CARD_BG = (36, 39, 44)

COLOR_FLOOR = (40, 43, 48)
COLOR_GRID = (55, 60, 68)
COLOR_WALL = (110, 115, 125)

COLOR_FLOOR_DIM = (22, 23, 25)
COLOR_GRID_DIM = (30, 32, 35)
COLOR_WALL_DIM = (50, 53, 58)

COLOR_PLAYER = (200, 0, 0)
COLOR_MOB = (147, 51, 234)
COLOR_MOB_ENRAGED = (235, 30, 120)
COLOR_MOB_STUNNED = (100, 149, 237)
COLOR_EXIT = (0, 220, 100)
COLOR_BOOSTER = (0, 210, 255)
COLOR_TRAP = (255, 120, 30)
COLOR_STUN_TEXT = (255, 215, 0)
COLOR_HP_TEXT = (255, 90, 90)
COLOR_SCORE_TEXT = (100, 220, 255)
COLOR_TEXT = (255, 255, 255)
COLOR_SUBTEXT = (180, 185, 195)
COLOR_HIGHLIGHT = (0, 255, 127)

# --- LIGHTING, SCORE, ITEMS & DIFFICULTY CONFIG ---
LIGHT_RADIUS = 4
STARTING_SCORE = 1000
GRACE_TURNS = 100
PENALTY_PER_TURN = 10
NUM_BOOSTERS = 18
NUM_TRAPS = 18

DIFFICULTY_SETTINGS = {
    "EASY": {"hp": 5, "alternating_mob": True, "color": (0, 220, 100)},
    "MEDIUM": {"hp": 5, "alternating_mob": False, "color": (255, 215, 0)},
    "HARD": {"hp": 3, "alternating_mob": False, "color": (255, 90, 90)},
    "HELL": {"hp": 1, "alternating_mob": False, "color": (185, 20, 40)}
}

def generate_maze(dungeon_map, loop_chance=0.15):
    visited = [[False for _ in range(GRID_HEIGHT)] for _ in range(GRID_WIDTH)]
    stack = []
    start_x, start_y = 1, 1
    dungeon_map[start_x][start_y] = 0
    visited[start_x][start_y] = True
    stack.append((start_x, start_y))

    while stack:
        cx, cy = stack[-1]
        neighbors = []
        directions = [("LEFT", -2, 0), ("RIGHT", 2, 0), ("UP", 0, -2), ("DOWN", 0, 2)]
        for direction, dx, dy in directions:
            nx, ny = cx + dx, cy + dy
            if 0 < nx < GRID_WIDTH - 1 and 0 < ny < GRID_HEIGHT - 1:
                if not visited[nx][ny]:
                    neighbors.append((nx, ny, cx + dx // 2, cy + dy // 2))
        if neighbors:
            nx, ny, wall_x, wall_y = random.choice(neighbors)
            dungeon_map[wall_x][wall_y] = 0
            dungeon_map[nx][ny] = 0
            visited[nx][ny] = True
            stack.append((nx, ny))
        else:
            stack.pop()

    for x in range(2, GRID_WIDTH - 2):
        for y in range(2, GRID_HEIGHT - 2):
            if dungeon_map[x][y] == 1:
                is_horizontal_bridge = (
                    dungeon_map[x - 1][y] == 0 and dungeon_map[x + 1][y] == 0
                    and dungeon_map[x][y - 1] == 1 and dungeon_map[x][y + 1] == 1
                )
                is_vertical_bridge = (
                    dungeon_map[x][y - 1] == 0 and dungeon_map[x][y + 1] == 0
                    and dungeon_map[x - 1][y] == 1 and dungeon_map[x + 1][y] == 1
                )
                if (is_horizontal_bridge or is_vertical_bridge) and random.random() < loop_chance:
                    dungeon_map[x][y] = 0

def start_new_game(difficulty_key):
    dungeon_map = [[1 for _ in range(GRID_HEIGHT)] for _ in range(GRID_WIDTH)]
    explored_map = [[False for _ in range(GRID_HEIGHT)] for _ in range(GRID_WIDTH)]
    generate_maze(dungeon_map, loop_chance=0.15)

    matrix = [[1 if dungeon_map[x][y] == 0 else 0 for x in range(GRID_WIDTH)] for y in range(GRID_HEIGHT)]
    pf_grid = PathGrid(matrix=matrix)

    p_x, p_y = 1, 1
    e_x, e_y = GRID_WIDTH - 2, GRID_HEIGHT - 2
    m_x, m_y = GRID_WIDTH - 2, 1

    dungeon_map[e_x][e_y] = 0
    dungeon_map[m_x][m_y] = 0

    reserved = {(p_x, p_y), (e_x, e_y), (m_x, m_y)}
    open_tiles = [
        (x, y)
        for x in range(1, GRID_WIDTH - 1)
        for y in range(1, GRID_HEIGHT - 1)
        if dungeon_map[x][y] == 0 and (x, y) not in reserved
    ]
    random.shuffle(open_tiles)

    boosters = {}
    for _ in range(min(NUM_BOOSTERS, len(open_tiles))):
        pos = open_tiles.pop()
        boosters[pos] = random.randint(1, 5) * 10

    traps = {}
    for _ in range(min(NUM_TRAPS, len(open_tiles))):
        pos = open_tiles.pop()
        traps[pos] = random.randint(1, 3) * 10

    config = DIFFICULTY_SETTINGS[difficulty_key]
    return (
        dungeon_map, explored_map, pf_grid,
        p_x, p_y, e_x, e_y, m_x, m_y,
        boosters, traps,
        config["hp"], config["hp"], config["alternating_mob"]
    )

game_state = "MENU"
selected_difficulty = "MEDIUM"
max_hp = 5
player_hp = 5
player_score = STARTING_SCORE
is_new_record = False
event_feedback_text = ""
event_feedback_color = COLOR_TEXT
alternating_mob = False
mob_rest_next_turn = False

DUNGEON_MAP = []
EXPLORED_MAP = []
point_boosters = {}
point_traps = {}
pf_grid = None
finder = AStarFinder()

player_grid_x, player_grid_y = 1, 1
exit_grid_x, exit_grid_y = GRID_WIDTH - 2, GRID_HEIGHT - 2
mob_grid_x, mob_grid_y = GRID_WIDTH - 2, 1

mob_stun_turns = 0
turn_count = 0
current_direction = None
rng_choices = []
is_waiting_for_choice = False
is_running = True
while is_running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            is_running = False

        elif event.type == pygame.KEYDOWN:
            if game_state == "MENU":
                chosen = None
                if event.key == pygame.K_1:
                    chosen = "EASY"
                elif event.key == pygame.K_2:
                    chosen = "MEDIUM"
                elif event.key == pygame.K_3:
                    chosen = "HARD"
                elif event.key == pygame.K_4:
                    chosen = "HELL"

                if chosen:
                    selected_difficulty = chosen
                    (
                        DUNGEON_MAP, EXPLORED_MAP, pf_grid,
                        player_grid_x, player_grid_y,
                        exit_grid_x, exit_grid_y,
                        mob_grid_x, mob_grid_y,
                        point_boosters, point_traps,
                        max_hp, player_hp, alternating_mob
                    ) = start_new_game(selected_difficulty)

                    player_score = STARTING_SCORE
                    is_new_record = False
                    event_feedback_text = ""
                    mob_stun_turns = 0
                    mob_rest_next_turn = False
                    turn_count = 0
                    current_direction = None
                    rng_choices = []
                    is_waiting_for_choice = False
                    game_state = "PLAYING"
                continue

            if game_state in ["WON", "GAME_OVER"]:
                if event.key == pygame.K_r:
                    footstep_channel.stop()
                    chaser_channel.stop()
                    game_state = "MENU"
                continue

            if not is_waiting_for_choice:
                if event.key in [pygame.K_LEFT, pygame.K_a]:
                    current_direction = "LEFT"
                    is_waiting_for_choice = True
                elif event.key in [pygame.K_RIGHT, pygame.K_d]:
                    current_direction = "RIGHT"
                    is_waiting_for_choice = True
                elif event.key in [pygame.K_UP, pygame.K_w]:
                    current_direction = "UP"
                    is_waiting_for_choice = True
                elif event.key in [pygame.K_DOWN, pygame.K_s]:
                    current_direction = "DOWN"
                    is_waiting_for_choice = True

                if is_waiting_for_choice:
                    rng_choices = [random.randint(1, 6) for _ in range(3)]

            else:
                steps = 0
                if event.key == pygame.K_1:
                    steps = rng_choices[0]
                elif event.key == pygame.K_2:
                    steps = rng_choices[1]
                elif event.key == pygame.K_3:
                    steps = rng_choices[2]

                if steps > 0:
                    turn_count += 1
                    event_feedback_text = ""

                    if turn_count > GRACE_TURNS:
                        player_score = max(0, player_score - PENALTY_PER_TURN)

                    moved_any_step = False

                    for _ in range(steps):
                        next_x = player_grid_x
                        next_y = player_grid_y

                        if current_direction == "LEFT":
                            next_x -= 1
                        elif current_direction == "RIGHT":
                            next_x += 1
                        elif current_direction == "UP":
                            next_y -= 1
                        elif current_direction == "DOWN":
                            next_y += 1

                        if 0 <= next_x < GRID_WIDTH and 0 <= next_y < GRID_HEIGHT:
                            if DUNGEON_MAP[next_x][next_y] == 0:
                                player_grid_x = next_x
                                player_grid_y = next_y
                                moved_any_step = True
                                pos = (player_grid_x, player_grid_y)

                                if pos in point_boosters:
                                    bonus = point_boosters.pop(pos)
                                    player_score += bonus
                                    event_feedback_text = f"+{bonus} PTS!"
                                    event_feedback_color = COLOR_BOOSTER

                                elif pos in point_traps:
                                    penalty = point_traps.pop(pos)
                                    player_score = max(0, player_score - penalty)
                                    event_feedback_text = f"TRAP! -{penalty} PTS"
                                    event_feedback_color = COLOR_TRAP

                                if player_grid_x == exit_grid_x and player_grid_y == exit_grid_y:
                                    game_state = "WON"
                                    if player_score > high_scores[selected_difficulty]:
                                        high_scores[selected_difficulty] = player_score
                                        save_high_scores(high_scores)
                                        is_new_record = True
                                    break

                                if player_grid_x == mob_grid_x and player_grid_y == mob_grid_y and mob_stun_turns == 0:
                                    player_hp -= 1
                                    mob_stun_turns = random.randint(2, 3)
                                    if player_hp <= 0:
                                        player_hp = 0
                                        game_state = "GAME_OVER"
                                        break
                            else:
                                break
                        else:
                            break

                    if moved_any_step and footstep_sound:
                        footstep_channel.play(footstep_sound)

                    is_waiting_for_choice = False
                    current_direction = None
                    rng_choices = []

                    if game_state == "PLAYING":
                        if mob_stun_turns > 0:
                            mob_stun_turns -= 1
                            mob_rest_next_turn = False
                        elif alternating_mob and mob_rest_next_turn:
                            mob_rest_next_turn = False
                        else:
                            if player_score <= 100:
                                min_roll, max_roll = 2, 5
                                mob_actions = 2
                            elif player_score <= 300:
                                min_roll, max_roll = 2, 5
                                mob_actions = 1
                            else:
                                min_roll, max_roll = 1, 4
                                mob_actions = 1

                            for _ in range(mob_actions):
                                if mob_stun_turns > 0 or game_state != "PLAYING":
                                    break

                                mob_steps = random.randint(min_roll, max_roll)

                                pf_grid.cleanup()
                                start_node = pf_grid.node(mob_grid_x, mob_grid_y)
                                end_node = pf_grid.node(player_grid_x, player_grid_y)

                                path, runs = finder.find_path(start_node, end_node, pf_grid)

                                if len(path) > 1:
                                    next_step_index = min(mob_steps, len(path) - 1)
                                    target_tile = path[next_step_index]

                                    mob_grid_x = target_tile.x
                                    mob_grid_y = target_tile.y

                                    if mob_grid_x == player_grid_x and mob_grid_y == player_grid_y:
                                        player_hp -= 1
                                        mob_stun_turns = random.randint(2, 3)
                                        if player_hp <= 0:
                                            player_hp = 0
                                            game_state = "GAME_OVER"
                                        break

                            if alternating_mob and mob_stun_turns == 0:
                                mob_rest_next_turn = True

                        dist_after_turn = math.sqrt((mob_grid_x - player_grid_x) ** 2 + (mob_grid_y - player_grid_y) ** 2)
                        if dist_after_turn <= CHASER_ALERT_RADIUS and mob_stun_turns == 0 and chaser_near_sound:
                            if not chaser_channel.get_busy():
                                chaser_channel.play(chaser_near_sound)
                        else:
                            if chaser_channel.get_busy():
                                chaser_channel.fadeout(400)
                    else:
                        chaser_channel.fadeout(400)
    screen.fill(COLOR_BG)

    if game_state == "MENU":
        title_surface = banner_font.render("RN dunGeon", True, COLOR_HIGHLIGHT)
        subtitle_surface = game_font.render("Select a Difficulty to Enter the Labyrinth:", True, COLOR_SUBTEXT)

        screen.blit(title_surface, title_surface.get_rect(center=(WINDOW_WIDTH // 2, 75)))
        screen.blit(subtitle_surface, subtitle_surface.get_rect(center=(WINDOW_WIDTH // 2, 125)))

        menu_options = [
            ("EASY", "Press [1] - EASY", "Truly easy", DIFFICULTY_SETTINGS["EASY"]["color"]),
            ("MEDIUM", "Press [2] - MEDIUM", "Moderate challenge", DIFFICULTY_SETTINGS["MEDIUM"]["color"]),
            ("HARD", "Press [3] - HARD", "Good luck.", DIFFICULTY_SETTINGS["HARD"]["color"]),
            ("HELL", "Press [4] - HELL", "...", DIFFICULTY_SETTINGS["HELL"]["color"])
        ]

        card_width = 620
        card_height = 84
        start_y = 170

        for idx, (diff_key, label, desc, accent_color) in enumerate(menu_options):
            card_x = (WINDOW_WIDTH - card_width) // 2
            card_y = start_y + idx * (card_height + 16)
            card_rect = pygame.Rect(card_x, card_y, card_width, card_height)

            pygame.draw.rect(screen, COLOR_CARD_BG, card_rect, border_radius=10)
            pygame.draw.rect(screen, accent_color, card_rect, 2, border_radius=10)

            label_surf = menu_font.render(label, True, accent_color)
            desc_surf = game_font.render(desc, True, COLOR_TEXT)
            best_surf = small_font.render(f"Best: {high_scores[diff_key]} PTS", True, COLOR_SCORE_TEXT)

            screen.blit(label_surf, (card_x + 25, card_y + 12))
            screen.blit(desc_surf, (card_x + 25, card_y + 46))
            screen.blit(best_surf, (card_x + card_width - best_surf.get_width() - 25, card_y + 16))

        controls_hint = game_font.render("WASD / Arrows to move  |  Keys 1, 2, 3 to roll steps  |  Reach the Green Exit", True, COLOR_SUBTEXT)
        screen.blit(controls_hint, controls_hint.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 35)))

        pygame.display.flip()
        clock.tick(60)
        continue

    if player_grid_x < 0:
        player_grid_x = 0
    if player_grid_x > GRID_WIDTH - 1:
        player_grid_x = GRID_WIDTH - 1
    if player_grid_y < 0:
        player_grid_y = 0
    if player_grid_y > GRID_HEIGHT - 1:
        player_grid_y = GRID_HEIGHT - 1

    for x in range(GRID_WIDTH):
        for y in range(GRID_HEIGHT):
            distance = math.sqrt((x - player_grid_x) ** 2 + (y - player_grid_y) ** 2)
            if distance <= LIGHT_RADIUS:
                EXPLORED_MAP[x][y] = True

    for x in range(GRID_WIDTH):
        for y in range(GRID_HEIGHT):
            distance = math.sqrt((x - player_grid_x) ** 2 + (y - player_grid_y) ** 2)
            rect_pos = (x * TILE_SIZE, (y * TILE_SIZE) + UI_HEIGHT, TILE_SIZE, TILE_SIZE)

            if distance <= LIGHT_RADIUS:
                if DUNGEON_MAP[x][y] == 1:
                    pygame.draw.rect(screen, COLOR_WALL, rect_pos)
                else:
                    pygame.draw.rect(screen, COLOR_FLOOR, rect_pos)
                pygame.draw.rect(screen, COLOR_GRID, rect_pos, 1)

            elif EXPLORED_MAP[x][y]:
                if DUNGEON_MAP[x][y] == 1:
                    pygame.draw.rect(screen, COLOR_WALL_DIM, rect_pos)
                else:
                    pygame.draw.rect(screen, COLOR_FLOOR_DIM, rect_pos)
                pygame.draw.rect(screen, COLOR_GRID_DIM, rect_pos, 1)

    for (bx, by) in point_boosters:
        b_dist = math.sqrt((bx - player_grid_x) ** 2 + (by - player_grid_y) ** 2)
        if b_dist <= LIGHT_RADIUS or EXPLORED_MAP[bx][by]:
            b_px = bx * TILE_SIZE + 2
            b_py = (by * TILE_SIZE) + UI_HEIGHT + 2
            pygame.draw.rect(screen, COLOR_BOOSTER, (b_px, b_py, TILE_SIZE - 4, TILE_SIZE - 4))

    for (tx, ty) in point_traps:
        t_dist = math.sqrt((tx - player_grid_x) ** 2 + (ty - player_grid_y) ** 2)
        if t_dist <= LIGHT_RADIUS:
            t_px = tx * TILE_SIZE + 2
            t_py = (ty * TILE_SIZE) + UI_HEIGHT + 2
            pygame.draw.rect(screen, COLOR_TRAP, (t_px, t_py, TILE_SIZE - 4, TILE_SIZE - 4))

    exit_distance = math.sqrt((exit_grid_x - player_grid_x) ** 2 + (exit_grid_y - player_grid_y) ** 2)
    if exit_distance <= LIGHT_RADIUS or EXPLORED_MAP[exit_grid_x][exit_grid_y]:
        exit_pixel_x = exit_grid_x * TILE_SIZE
        exit_pixel_y = (exit_grid_y * TILE_SIZE) + UI_HEIGHT
        pygame.draw.rect(screen, COLOR_EXIT, (exit_pixel_x, exit_pixel_y, TILE_SIZE, TILE_SIZE))

    player_pixel_x = player_grid_x * TILE_SIZE
    player_pixel_y = (player_grid_y * TILE_SIZE) + UI_HEIGHT
    pygame.draw.rect(screen, COLOR_PLAYER, (player_pixel_x, player_pixel_y, TILE_SIZE, TILE_SIZE))

    mob_distance = math.sqrt((mob_grid_x - player_grid_x) ** 2 + (mob_grid_y - player_grid_y) ** 2)
    if mob_distance <= LIGHT_RADIUS or EXPLORED_MAP[mob_grid_x][mob_grid_y]:
        mob_pixel_x = mob_grid_x * TILE_SIZE
        mob_pixel_y = (mob_grid_y * TILE_SIZE) + UI_HEIGHT
        if mob_stun_turns > 0:
            active_mob_color = COLOR_MOB_STUNNED
        elif player_score <= 300:
            active_mob_color = COLOR_MOB_ENRAGED
        else:
            active_mob_color = COLOR_MOB
        pygame.draw.rect(screen, active_mob_color, (mob_pixel_x, mob_pixel_y, TILE_SIZE, TILE_SIZE))

    pygame.draw.rect(screen, COLOR_UI_BG, (0, 0, WINDOW_WIDTH, UI_HEIGHT))
    pygame.draw.line(screen, COLOR_GRID, (0, UI_HEIGHT - 2), (WINDOW_WIDTH, UI_HEIGHT - 2), 2)

    hp_surface = game_font.render(f"HP: {player_hp}/{max_hp} [{selected_difficulty}]", True, COLOR_HP_TEXT)
    screen.blit(hp_surface, (WINDOW_WIDTH - 245, 12))

    current_score_color = COLOR_HP_TEXT if player_score <= 300 else COLOR_SCORE_TEXT
    score_surface = game_font.render(f"PTS: {player_score} (Best: {high_scores[selected_difficulty]})", True, current_score_color)
    screen.blit(score_surface, (WINDOW_WIDTH - 285, 44))

    if game_state == "PLAYING":
        if event_feedback_text:
            fb_surface = small_font.render(event_feedback_text, True, event_feedback_color)
            screen.blit(fb_surface, (WINDOW_WIDTH - 480, 14))
        elif player_score <= 100:
            rage_surface = small_font.render("HUNTER FRENZY (2x)!", True, COLOR_HP_TEXT)
            screen.blit(rage_surface, (WINDOW_WIDTH - 480, 14))
        elif player_score <= 300:
            rage_surface = small_font.render("HUNTER ENRAGED (+1)!", True, COLOR_MOB_ENRAGED)
            screen.blit(rage_surface, (WINDOW_WIDTH - 480, 14))

        if mob_stun_turns > 0:
            status_surface = small_font.render(f"STUNNED: {mob_stun_turns}t", True, COLOR_STUN_TEXT)
            screen.blit(status_surface, (WINDOW_WIDTH - 480, 46))
        elif alternating_mob and mob_rest_next_turn:
            status_surface = small_font.render("RESTING...", True, COLOR_SUBTEXT)
            screen.blit(status_surface, (WINDOW_WIDTH - 480, 46))

    if game_state == "WON":
        record_tag = "  [NEW HIGH SCORE!]" if is_new_record else ""
        win_ui = game_font.render(f"ESCAPED! Score: {player_score} PTS{record_tag}  |  Press 'R' for Menu.", True, COLOR_EXIT)
        screen.blit(win_ui, (20, 25))

        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT - UI_HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 16, 17, 180))
        screen.blit(overlay, (0, UI_HEIGHT))

        banner_text = banner_font.render("DUNGEON ESCAPED!", True, COLOR_EXIT)
        sub_text = game_font.render(f"Difficulty: {selected_difficulty}  |  Score: {player_score} PTS{record_tag}  |  Press R for Menu", True, COLOR_TEXT)
        screen.blit(banner_text, banner_text.get_rect(center=(WINDOW_WIDTH // 2, (WINDOW_HEIGHT + UI_HEIGHT) // 2 - 25)))
        screen.blit(sub_text, sub_text.get_rect(center=(WINDOW_WIDTH // 2, (WINDOW_HEIGHT + UI_HEIGHT) // 2 + 25)))

    elif game_state == "GAME_OVER":
        lose_ui = game_font.render("OUT OF HP! Press 'R' for Difficulty Menu.", True, COLOR_HP_TEXT)
        screen.blit(lose_ui, (20, 25))

        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT - UI_HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 16, 17, 195))
        screen.blit(overlay, (0, UI_HEIGHT))

        banner_text = banner_font.render("YOU DIED!", True, COLOR_HP_TEXT)
        sub_text = game_font.render(f"Difficulty: {selected_difficulty}  |  Survived {turn_count} turns  |  Press R for Menu", True, COLOR_TEXT)
        screen.blit(banner_text, banner_text.get_rect(center=(WINDOW_WIDTH // 2, (WINDOW_HEIGHT + UI_HEIGHT) // 2 - 25)))
        screen.blit(sub_text, sub_text.get_rect(center=(WINDOW_WIDTH // 2, (WINDOW_HEIGHT + UI_HEIGHT) // 2 + 25)))

    elif is_waiting_for_choice:
        instruction_surface = game_font.render(f"Direction: {current_direction}. Choose steps: Press 1, 2, or 3", True, COLOR_HIGHLIGHT)
        screen.blit(instruction_surface, (20, 15))
        options_text = f" -> {rng_choices[0]} tiles   |   -> {rng_choices[1]} tiles   |   -> {rng_choices[2]} tiles"
        options_surface = game_font.render(options_text, True, COLOR_TEXT)
        screen.blit(options_surface, (20, 45))
    else:
        prompt_surface = game_font.render(f"Turn {turn_count} | Press Arrow keys or WASD to select direction...", True, COLOR_TEXT)
        screen.blit(prompt_surface, (20, 25))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
