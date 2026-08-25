import tkinter as tk
from PIL import Image, ImageTk
import json
import random
import shutil
import subprocess
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
SCORE_SAVE_FILE = BASE_DIR / "score_data.json"
SOUND_DIR = BASE_DIR / "assets/snd"
AUDIO_PLAYER = shutil.which("afplay")
SOUND_FILES = {
    "die": SOUND_DIR / "die.mp3",
    "hit": SOUND_DIR / "hit.mp3",
    "point": SOUND_DIR / "point.mp3",
    "swooshing": SOUND_DIR / "swooshing.mp3",
    "wing": SOUND_DIR / "wing.mp3",
}
active_sound_players = []


def play_sound(sound_name):
    global active_sound_players

    sound_path = SOUND_FILES.get(sound_name)
    if AUDIO_PLAYER is None or sound_path is None or not sound_path.is_file():
        return

    active_sound_players = [
        player for player in active_sound_players if player.poll() is None
    ]

    try:
        player = subprocess.Popen(
            [AUDIO_PLAYER, str(sound_path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        active_sound_players.append(player)
    except OSError:
        pass


def load_score_data():
    try:
        saved_data = json.loads(SCORE_SAVE_FILE.read_text(encoding="utf-8"))
        saved_last_score = max(0, int(saved_data.get("last_score", 0)))
        saved_best_score = max(
            saved_last_score,
            int(saved_data.get("best_score", 0)),
        )
        return saved_last_score, saved_best_score
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return 0, 0


def save_score_data(saved_last_score, saved_best_score):
    save_file_temp = SCORE_SAVE_FILE.with_suffix(".tmp")
    saved_data = {
        "last_score": saved_last_score,
        "best_score": saved_best_score,
    }

    try:
        save_file_temp.write_text(
            json.dumps(saved_data, indent=2) + "\n",
            encoding="utf-8",
        )
        save_file_temp.replace(SCORE_SAVE_FILE)
    except OSError:
        # dont crash the game if saving fails
        pass

root = tk.Tk()
root.title("Flappy Bird")
root.resizable(width=False, height=False)

GAME_WIDTH = 360
GAME_HEIGHT = 640

canvas = tk.Canvas(root, width=GAME_WIDTH, height=GAME_HEIGHT, bg="#70c5ce", highlightthickness=0)
canvas.pack()

bg_file = Image.open(BASE_DIR / "assets/backround.png")
bg_resized = bg_file.resize((GAME_WIDTH, GAME_HEIGHT), Image.Resampling.LANCZOS)
bg_image = ImageTk.PhotoImage(bg_resized)
canvas.create_image(0, 0, image=bg_image, anchor=tk.NW)

logo_file = Image.open(BASE_DIR / "assets/logo.png")
logo_resized = logo_file.resize((220, 60), Image.Resampling.LANCZOS)
logo_image = ImageTk.PhotoImage(logo_resized)

center_x = GAME_WIDTH // 2
logo_y = 200
logo_sprite = canvas.create_image(center_x, logo_y, image=logo_image, anchor=tk.CENTER)

btn_file = Image.open(BASE_DIR / "assets/start_btn.png")
btn_resized = btn_file.resize((120, 40), Image.Resampling.LANCZOS)
btn_image = ImageTk.PhotoImage(btn_resized)

btn_y = 350
btn_sprite = canvas.create_image(center_x, btn_y, image=btn_image, anchor=tk.CENTER)

GRASS_HEIGHT = 56
GRASS_Y = GAME_HEIGHT - GRASS_HEIGHT

grass_file = Image.open(BASE_DIR / "assets/grass.png")
grass_resized = grass_file.resize((GAME_WIDTH, GRASS_HEIGHT), Image.Resampling.LANCZOS)
grass_image = ImageTk.PhotoImage(grass_resized)

grass1 = canvas.create_image(0, GRASS_Y, image=grass_image, anchor=tk.NW)
grass2 = canvas.create_image(GAME_WIDTH, GRASS_Y, image=grass_image, anchor=tk.NW)

PIPE_WIDTH = 52
PIPE_GAP = 130
PIPE_DISTANCE = 280

pipe_source = Image.open(BASE_DIR / "assets/pipes/pipe_highres.png").convert("RGBA")
pipe_source_height = round(pipe_source.height * (PIPE_WIDTH / pipe_source.width))
pipe_source = pipe_source.resize(
    (PIPE_WIDTH, pipe_source_height),
    Image.Resampling.LANCZOS,
)

# keep the pipe cap the same size
# only strech the middle part
PIPE_CAP_HEIGHT = 24
pipe_cap = pipe_source.crop((0, 0, PIPE_WIDTH, PIPE_CAP_HEIGHT))
pipe_shaft_row = pipe_source.crop(
    (0, PIPE_CAP_HEIGHT + 8, PIPE_WIDTH, PIPE_CAP_HEIGHT + 9)
)

BIRD_WIDTH = 51
BIRD_HEIGHT = 36
BIRD_HITBOX_WIDTH = 42
BIRD_HITBOX_HEIGHT = 28
BIRD_X = 90
BIRD_START_Y = GAME_HEIGHT // 2
BIRD_GRAVITY = 0.32
BIRD_FLAP_SPEED = -6.2
BIRD_MAX_FALL_SPEED = 7.5
BIRD_TILT_ANGLES = range(-75, 30, 5)

bird_source_frames = []
for bird_file in ("wings_up.png", "wings_down.png"):
    bird_frame = Image.open(BASE_DIR / "assets/bird" / bird_file)
    bird_frame = bird_frame.resize((BIRD_WIDTH, BIRD_HEIGHT), Image.Resampling.NEAREST)
    bird_source_frames.append(bird_frame)

bird_images = {}
for frame_number, bird_frame in enumerate(bird_source_frames):
    for tilt_angle in BIRD_TILT_ANGLES:
        tilted_frame = bird_frame.rotate(
            tilt_angle, resample=Image.Resampling.BICUBIC, expand=True
        )
        bird_images[(frame_number, tilt_angle)] = ImageTk.PhotoImage(tilted_frame)

bird_sprite = canvas.create_image(
    BIRD_X,
    BIRD_START_Y,
    image=bird_images[(0, 0)],
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)

number_sources = {}
for number in range(10):
    number_sources[number] = Image.open(
        BASE_DIR / "assets/numbers" / f"{number}.png"
    ).convert("RGBA")


def render_number_image(value, scale, spacing=1):
    digits = [number_sources[int(character)] for character in str(max(0, int(value)))]
    scaled_digits = [
        digit.resize(
            (digit.width * scale, digit.height * scale),
            Image.Resampling.NEAREST,
        )
        for digit in digits
    ]
    gap = spacing * scale
    total_width = sum(digit.width for digit in scaled_digits) + gap * (
        len(scaled_digits) - 1
    )
    total_height = max(digit.height for digit in scaled_digits)
    number_image = Image.new("RGBA", (total_width, total_height), (0, 0, 0, 0))

    current_x = 0
    for digit in scaled_digits:
        number_image.alpha_composite(digit, (current_x, 0))
        current_x += digit.width + gap

    return number_image


def update_live_score_image(value):
    canvas.live_score_ref = ImageTk.PhotoImage(render_number_image(value, scale=4))
    canvas.itemconfigure(score_sprite, image=canvas.live_score_ref)


def update_board_score_images(current_score, current_best):
    canvas.board_score_ref = ImageTk.PhotoImage(
        render_number_image(current_score, scale=2)
    )
    canvas.board_best_ref = ImageTk.PhotoImage(
        render_number_image(current_best, scale=2)
    )
    canvas.itemconfigure(board_score_sprite, image=canvas.board_score_ref)
    canvas.itemconfigure(board_best_sprite, image=canvas.board_best_ref)


initial_live_score_image = ImageTk.PhotoImage(render_number_image(0, scale=4))
score_sprite = canvas.create_image(
    center_x,
    55,
    image=initial_live_score_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)

get_ready_file = Image.open(BASE_DIR / "assets/getready.png")
get_ready_file = get_ready_file.resize(
    (get_ready_file.width * 2, get_ready_file.height * 2),
    Image.Resampling.NEAREST,
)
get_ready_image = ImageTk.PhotoImage(get_ready_file)
get_ready_sprite = canvas.create_image(
    center_x,
    245,
    image=get_ready_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)

countdown_images = {}
for number in (1, 2, 3):
    number_file = number_sources[number]
    number_file = number_file.resize(
        (number_file.width * 6, number_file.height * 6),
        Image.Resampling.NEAREST,
    )
    countdown_images[number] = ImageTk.PhotoImage(number_file)

countdown_sprite = canvas.create_image(
    center_x,
    325,
    image=countdown_images[3],
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)


def load_pixel_art(relative_path, scale):
    image_file = Image.open(BASE_DIR / relative_path).convert("RGBA")
    image_file = image_file.resize(
        (image_file.width * scale, image_file.height * scale),
        Image.Resampling.NEAREST,
    )
    return ImageTk.PhotoImage(image_file)


tap_image = load_pixel_art("assets/tap.png", 2)
start_instruction_image = load_pixel_art("assets/start_instruction.png", 2)
tap_sprite = canvas.create_image(
    center_x,
    335,
    image=tap_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)
start_instruction_sprite = canvas.create_image(
    center_x,
    415,
    image=start_instruction_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)


pause_image = load_pixel_art("assets/pause.png", 3)
continue_image = load_pixel_art("assets/continue.png", 3)
menu_image = load_pixel_art("assets/menu.png", 3)
game_over_image = load_pixel_art("assets/gameover.png", 2)
restart_image = load_pixel_art("assets/restart.png", 2)
score_title_image = load_pixel_art("assets/score.png", 3)
score_board_image = load_pixel_art("assets/score/board.png", 2)
medal_images = {
    "bronze": load_pixel_art("assets/score/bronze.png", 2),
    "silver": load_pixel_art("assets/score/silver.png", 2),
    "gold": load_pixel_art("assets/score/gold.png", 2),
}

main_score_button_sprite = canvas.create_image(
    center_x,
    410,
    image=score_title_image,
    anchor=tk.CENTER,
)
pause_button_sprite = canvas.create_image(
    GAME_WIDTH - 28,
    30,
    image=pause_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)
pause_panel_sprite = canvas.create_rectangle(
    48,
    105,
    GAME_WIDTH - 48,
    420,
    fill="#ded895",
    outline="#554b38",
    width=4,
    state=tk.HIDDEN,
)
pause_title_sprite = canvas.create_text(
    center_x,
    140,
    text="PAUSED",
    fill="white",
    font=("Arial", 27, "bold"),
    state=tk.HIDDEN,
)
score_title_sprite = canvas.create_image(
    center_x,
    190,
    image=score_title_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)
score_board_sprite = canvas.create_image(
    center_x,
    275,
    image=score_board_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)
medal_sprite = canvas.create_image(
    114,
    278,
    image=medal_images["bronze"],
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)
initial_board_score_image = ImageTk.PhotoImage(render_number_image(0, scale=2))
initial_board_best_image = ImageTk.PhotoImage(render_number_image(0, scale=2))
board_score_sprite = canvas.create_image(
    276,
    267,
    image=initial_board_score_image,
    anchor=tk.E,
    state=tk.HIDDEN,
)
board_best_sprite = canvas.create_image(
    276,
    313,
    image=initial_board_best_image,
    anchor=tk.E,
    state=tk.HIDDEN,
)
continue_button_sprite = canvas.create_image(
    112,
    375,
    image=continue_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)
menu_button_sprite = canvas.create_image(
    218,
    375,
    image=menu_image,
    anchor=tk.CENTER,
    state=tk.HIDDEN,
)

active_pipes = []


def get_pipe_images(top_height, bottom_height):
    def build_pipe(height, cap_at_top):
        height = max(PIPE_CAP_HEIGHT, int(height))
        shaft_height = height - PIPE_CAP_HEIGHT
        pipe_image = Image.new("RGBA", (PIPE_WIDTH, height), (0, 0, 0, 0))

        if shaft_height:
            shaft = pipe_shaft_row.resize(
                (PIPE_WIDTH, shaft_height),
                Image.Resampling.NEAREST,
            )
            pipe_image.paste(shaft, (0, PIPE_CAP_HEIGHT), shaft)

        pipe_image.paste(pipe_cap, (0, 0), pipe_cap)

        if not cap_at_top:
            pipe_image = pipe_image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

        return ImageTk.PhotoImage(pipe_image)

    top_image = build_pipe(top_height, cap_at_top=False)
    bottom_image = build_pipe(bottom_height, cap_at_top=True)
    return top_image, bottom_image



game_is_running = False
game_over = False
game_is_paused = False
countdown_in_progress = False
waiting_for_countdown_input = False
countdown_job = None
game_loop_job = None
COUNTDOWN_INPUT_DELAY_MS = 150
COUNTDOWN_START_DELAY_MS = 250
COUNTDOWN_STEP_MS = 700
BASE_SCROLL_SPEED = 3.2
MAX_SCROLL_SPEED = 6.0
SPEED_INCREASE_PER_POINT = 0.08
scroll_speed = BASE_SCROLL_SPEED
bird_y = float(BIRD_START_Y)
bird_velocity = 0.0
bird_animation_tick = 0
score = 0
last_score, best_score = load_score_data()
game_over_sprite = None
restart_sprite = None


def spawn_pipe_pair(start_x):
    gap_center = random.randint(160, GRASS_Y - 160)

    top_height = gap_center - (PIPE_GAP // 2)
    bottom_height = GRASS_Y - (gap_center + (PIPE_GAP // 2))

    t_img, b_img = get_pipe_images(top_height, bottom_height)

    # put both pipes on the screen
    top_pipe = canvas.create_image(start_x, 0, image=t_img, anchor=tk.NW)
    bottom_pipe = canvas.create_image(start_x, GRASS_Y - bottom_height, image=b_img, anchor=tk.NW)

    pipe_data = {
        "top": top_pipe,
        "bottom": bottom_pipe,
        "x": start_x,
        "t_img": t_img,
        "b_img": b_img,
        "passed": False,
    }
    active_pipes.append(pipe_data)

    # keep the bird and grass in front
    canvas.tag_raise(grass1)
    canvas.tag_raise(grass2)
    canvas.tag_raise(bird_sprite)
    canvas.tag_raise(score_sprite)


def rectangles_overlap(first, second):
    return not (
        first[2] <= second[0]
        or first[0] >= second[2]
        or first[3] <= second[1]
        or first[1] >= second[3]
    )


def bird_hit_something():
    half_width = BIRD_HITBOX_WIDTH / 2
    half_height = BIRD_HITBOX_HEIGHT / 2
    bird_box = (
        BIRD_X - half_width,
        bird_y - half_height,
        BIRD_X + half_width,
        bird_y + half_height,
    )

    if bird_box[1] <= 0 or bird_box[3] >= GRASS_Y:
        return True

    for pipe in active_pipes:
        top_box = canvas.bbox(pipe["top"])
        bottom_box = canvas.bbox(pipe["bottom"])
        if (top_box and rectangles_overlap(bird_box, top_box)) or (
            bottom_box and rectangles_overlap(bird_box, bottom_box)
        ):
            return True

    return False


def get_bird_tilt_angle():
    if bird_velocity < 0:
        tilt = min(25, (-bird_velocity / abs(BIRD_FLAP_SPEED)) * 25)
    else:
        tilt = max(-75, -bird_velocity * 7.5)

    return int(round(tilt / 5) * 5)


def get_medal_name(current_score):
    if current_score > 100:
        return "gold"
    if current_score > 75:
        return "silver"
    if current_score > 50:
        return "bronze"
    return None


def show_score_board(display_score=None, medal_score=None):
    if display_score is None:
        display_score = score

    displayed_best = max(best_score, display_score)
    update_board_score_images(display_score, displayed_best)
    canvas.itemconfigure(score_title_sprite, state=tk.NORMAL)
    canvas.itemconfigure(score_board_sprite, state=tk.NORMAL)
    canvas.itemconfigure(board_score_sprite, state=tk.NORMAL)
    canvas.itemconfigure(board_best_sprite, state=tk.NORMAL)

    if medal_score is None:
        medal_score = display_score

    medal_name = get_medal_name(medal_score)
    if medal_name is None:
        canvas.itemconfigure(medal_sprite, state=tk.HIDDEN)
    else:
        canvas.itemconfigure(
            medal_sprite,
            image=medal_images[medal_name],
            state=tk.NORMAL,
        )


def hide_score_board():
    canvas.itemconfigure(score_title_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(score_board_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(medal_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(board_score_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(board_best_sprite, state=tk.HIDDEN)


def show_main_score_board(event=None):
    if game_is_running or countdown_in_progress or game_over:
        return "break"

    play_sound("swooshing")
    canvas.itemconfigure(logo_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(btn_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(main_score_button_sprite, state=tk.HIDDEN)
    canvas.coords(menu_button_sprite, center_x, 375)
    canvas.itemconfigure(menu_button_sprite, state=tk.NORMAL)
    show_score_board(display_score=last_score, medal_score=last_score)

    for item in (
        score_title_sprite,
        score_board_sprite,
        medal_sprite,
        board_score_sprite,
        board_best_sprite,
        menu_button_sprite,
    ):
        canvas.tag_raise(item)

    return "break"


def pause_game(event=None):
    global game_is_paused, game_loop_job

    if not game_is_running or game_is_paused:
        return "break"

    play_sound("swooshing")
    game_is_paused = True
    if game_loop_job is not None:
        root.after_cancel(game_loop_job)
        game_loop_job = None

    canvas.itemconfigure(score_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_button_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_panel_sprite, state=tk.NORMAL)
    canvas.itemconfigure(pause_title_sprite, state=tk.NORMAL)
    canvas.itemconfigure(continue_button_sprite, state=tk.NORMAL)
    canvas.itemconfigure(menu_button_sprite, state=tk.NORMAL)
    show_score_board()

    for item in (
        pause_panel_sprite,
        pause_title_sprite,
        score_title_sprite,
        score_board_sprite,
        medal_sprite,
        board_score_sprite,
        board_best_sprite,
        continue_button_sprite,
        menu_button_sprite,
    ):
        canvas.tag_raise(item)

    return "break"


def resume_game(event=None):
    global game_is_paused

    if not game_is_running or not game_is_paused:
        return "break"

    play_sound("swooshing")
    game_is_paused = False
    canvas.itemconfigure(pause_panel_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_title_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(continue_button_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(menu_button_sprite, state=tk.HIDDEN)
    hide_score_board()
    canvas.itemconfigure(score_sprite, state=tk.NORMAL)
    canvas.itemconfigure(pause_button_sprite, state=tk.NORMAL)
    update_game_world()
    return "break"


def toggle_pause(event=None):
    if game_is_paused:
        return resume_game(event)
    return pause_game(event)


def return_to_menu(event=None):
    global game_is_running, game_over, game_is_paused, countdown_in_progress
    global waiting_for_countdown_input, countdown_job, game_loop_job
    global game_over_sprite, restart_sprite

    play_sound("swooshing")

    if countdown_job is not None:
        root.after_cancel(countdown_job)
        countdown_job = None
    if game_loop_job is not None:
        root.after_cancel(game_loop_job)
        game_loop_job = None

    game_is_running = False
    game_over = False
    game_is_paused = False
    countdown_in_progress = False
    waiting_for_countdown_input = False

    for pipe in active_pipes:
        canvas.delete(pipe["top"])
        canvas.delete(pipe["bottom"])
    active_pipes.clear()

    if game_over_sprite is not None:
        canvas.delete(game_over_sprite)
        game_over_sprite = None
    if restart_sprite is not None:
        canvas.delete(restart_sprite)
        restart_sprite = None

    canvas.itemconfigure(bird_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(score_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_button_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_panel_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_title_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(continue_button_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(menu_button_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(get_ready_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(countdown_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(tap_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(start_instruction_sprite, state=tk.HIDDEN)
    hide_score_board()
    canvas.itemconfigure(logo_sprite, state=tk.NORMAL)
    canvas.itemconfigure(btn_sprite, state=tk.NORMAL)
    canvas.itemconfigure(main_score_button_sprite, state=tk.NORMAL)
    canvas.tag_raise(logo_sprite)
    canvas.tag_raise(btn_sprite)
    canvas.tag_raise(main_score_button_sprite)
    return "break"


def end_game():
    global game_is_running, game_over, last_score, best_score
    global game_over_sprite, restart_sprite, game_loop_job

    game_is_running = False
    game_over = True
    game_loop_job = None
    play_sound("hit")
    root.after(180, lambda: play_sound("die"))
    last_score = score
    best_score = max(best_score, score)
    save_score_data(last_score, best_score)
    canvas.itemconfigure(score_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_button_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_panel_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_title_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(continue_button_sprite, state=tk.HIDDEN)
    game_over_sprite = canvas.create_image(
        center_x,
        135,
        image=game_over_image,
        anchor=tk.CENTER,
    )
    restart_sprite = canvas.create_image(
        center_x,
        425,
        image=restart_image,
        anchor=tk.CENTER,
    )
    canvas.coords(menu_button_sprite, center_x, 375)
    canvas.itemconfigure(menu_button_sprite, state=tk.NORMAL)
    show_score_board()

    for item in (
        game_over_sprite,
        score_title_sprite,
        score_board_sprite,
        medal_sprite,
        board_score_sprite,
        board_best_sprite,
        menu_button_sprite,
        restart_sprite,
    ):
        canvas.tag_raise(item)


def arm_countdown_input():
    global waiting_for_countdown_input, countdown_job

    countdown_job = None
    if countdown_in_progress:
        waiting_for_countdown_input = True


def begin_countdown(event=None):
    global waiting_for_countdown_input, countdown_job

    if not countdown_in_progress or not waiting_for_countdown_input:
        return "break"

    waiting_for_countdown_input = False
    play_sound("swooshing")
    canvas.itemconfigure(tap_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(start_instruction_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(bird_sprite, state=tk.NORMAL)
    canvas.tag_raise(bird_sprite)
    countdown_job = root.after(
        COUNTDOWN_START_DELAY_MS,
        lambda: show_countdown_number(3),
    )
    return "break"


def finish_countdown():
    global game_is_running, countdown_in_progress, countdown_job, bird_velocity

    if not countdown_in_progress:
        return

    countdown_job = None
    countdown_in_progress = False
    canvas.itemconfigure(get_ready_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(countdown_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(tap_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(start_instruction_sprite, state=tk.HIDDEN)
    update_live_score_image(score)
    canvas.itemconfigure(score_sprite, state=tk.NORMAL)
    canvas.itemconfigure(pause_button_sprite, state=tk.NORMAL)
    canvas.tag_raise(pause_button_sprite)

    bird_velocity = BIRD_FLAP_SPEED
    spawn_pipe_pair(GAME_WIDTH + 100)
    spawn_pipe_pair(GAME_WIDTH + 100 + PIPE_DISTANCE)

    game_is_running = True
    update_game_world()


def show_countdown_number(number):
    global countdown_job

    if not countdown_in_progress:
        return

    if number < 1:
        finish_countdown()
        return

    canvas.itemconfigure(
        countdown_sprite,
        image=countdown_images[number],
        state=tk.NORMAL,
    )
    countdown_job = root.after(
        COUNTDOWN_STEP_MS,
        lambda: show_countdown_number(number - 1),
    )


def update_game_world():
    global bird_y, bird_velocity, bird_animation_tick, score, game_loop_job
    global scroll_speed

    game_loop_job = None
    if not game_is_running or game_is_paused:
        return

    bird_velocity = min(bird_velocity + BIRD_GRAVITY, BIRD_MAX_FALL_SPEED)
    bird_y += bird_velocity
    canvas.coords(bird_sprite, BIRD_X, bird_y)

    bird_animation_tick += 1
    frame = (bird_animation_tick // 6) % len(bird_source_frames)
    tilt_angle = get_bird_tilt_angle()
    canvas.itemconfigure(bird_sprite, image=bird_images[(frame, tilt_angle)])

    canvas.move(grass1, -scroll_speed, 0)
    canvas.move(grass2, -scroll_speed, 0)

    g1_coords = canvas.coords(grass1)
    g2_coords = canvas.coords(grass2)

    if g1_coords and g1_coords[0] <= -GAME_WIDTH:
        canvas.coords(grass1, g2_coords[0] + GAME_WIDTH, GRASS_Y)
    if g2_coords and g2_coords[0] <= -GAME_WIDTH:
        canvas.coords(grass2, g1_coords[0] + GAME_WIDTH, GRASS_Y)

    # move the pipes
    for pipe in active_pipes[:]:
        canvas.move(pipe["top"], -scroll_speed, 0)
        canvas.move(pipe["bottom"], -scroll_speed, 0)

        pipe_coords = canvas.coords(pipe["top"])
        if pipe_coords:
            pipe["x"] = pipe_coords[0]

        if not pipe["passed"] and pipe["x"] + PIPE_WIDTH < BIRD_X:
            pipe["passed"] = True
            score += 1
            scroll_speed = min(
                MAX_SCROLL_SPEED,
                BASE_SCROLL_SPEED + score * SPEED_INCREASE_PER_POINT,
            )
            play_sound("point")
            update_live_score_image(score)

        if pipe["x"] < -PIPE_WIDTH:
            canvas.delete(pipe["top"])
            canvas.delete(pipe["bottom"])
            active_pipes.remove(pipe)

    if len(active_pipes) == 0 or active_pipes[-1]["x"] <= GAME_WIDTH + PIPE_WIDTH - PIPE_DISTANCE:
        spawn_pipe_pair(GAME_WIDTH + 50)

    if bird_hit_something():
        end_game()
        return

    game_loop_job = root.after(15, update_game_world)


def flap(event=None):
    global bird_velocity

    if game_is_running and not game_is_paused:
        play_sound("wing")
        bird_velocity = BIRD_FLAP_SPEED
    elif countdown_in_progress and waiting_for_countdown_input:
        begin_countdown(event)
    elif game_over:
        start_game()


def start_game(event=None):
    global game_is_running, game_over, bird_y, bird_velocity
    global bird_animation_tick, score, game_over_sprite, restart_sprite
    global game_is_paused, countdown_in_progress, waiting_for_countdown_input
    global countdown_job, scroll_speed

    if game_is_running or countdown_in_progress:
        return

    play_sound("swooshing")
    canvas.itemconfigure(logo_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(btn_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(main_score_button_sprite, state=tk.HIDDEN)

    for pipe in active_pipes:
        canvas.delete(pipe["top"])
        canvas.delete(pipe["bottom"])
    active_pipes.clear()

    if game_over_sprite is not None:
        canvas.delete(game_over_sprite)
        game_over_sprite = None
    if restart_sprite is not None:
        canvas.delete(restart_sprite)
        restart_sprite = None

    bird_y = float(BIRD_START_Y)
    bird_velocity = 0.0
    bird_animation_tick = 0
    score = 0
    scroll_speed = BASE_SCROLL_SPEED
    canvas.coords(bird_sprite, BIRD_X, bird_y)
    canvas.itemconfigure(bird_sprite, image=bird_images[(0, 25)], state=tk.HIDDEN)
    update_live_score_image(score)
    canvas.itemconfigure(score_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_button_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_panel_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(pause_title_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(continue_button_sprite, state=tk.HIDDEN)
    canvas.coords(menu_button_sprite, 218, 375)
    canvas.itemconfigure(menu_button_sprite, state=tk.HIDDEN)
    hide_score_board()
    canvas.itemconfigure(get_ready_sprite, state=tk.NORMAL)
    canvas.itemconfigure(countdown_sprite, state=tk.HIDDEN)
    canvas.itemconfigure(tap_sprite, state=tk.NORMAL)
    canvas.itemconfigure(start_instruction_sprite, state=tk.NORMAL)
    canvas.tag_raise(get_ready_sprite)
    canvas.tag_raise(tap_sprite)
    canvas.tag_raise(start_instruction_sprite)
    canvas.tag_raise(countdown_sprite)

    game_is_running = False
    game_over = False
    game_is_paused = False
    countdown_in_progress = True
    waiting_for_countdown_input = False

    countdown_job = root.after(
        COUNTDOWN_INPUT_DELAY_MS,
        arm_countdown_input,
    )
    return "break"


def close_game():
    for player in active_sound_players:
        if player.poll() is None:
            try:
                player.terminate()
            except OSError:
                pass
    root.destroy()


canvas.tag_bind(btn_sprite, "<Button-1>", start_game)
canvas.tag_bind(main_score_button_sprite, "<Button-1>", show_main_score_board)
canvas.tag_bind(pause_button_sprite, "<Button-1>", pause_game)
canvas.tag_bind(continue_button_sprite, "<Button-1>", resume_game)
canvas.tag_bind(menu_button_sprite, "<Button-1>", return_to_menu)
canvas.bind("<Button-1>", flap)
root.bind("<space>", flap)
root.bind("<Up>", flap)
root.bind("<Escape>", toggle_pause)
root.bind("<p>", toggle_pause)
root.protocol("WM_DELETE_WINDOW", close_game)
root.focus_set()

canvas.bg_ref = bg_image
canvas.logo_ref = logo_image
canvas.btn_ref = btn_image
canvas.grass_ref = grass_image
canvas.bird_refs = bird_images
canvas.get_ready_ref = get_ready_image
canvas.countdown_refs = countdown_images
canvas.tap_ref = tap_image
canvas.start_instruction_ref = start_instruction_image
canvas.pause_ref = pause_image
canvas.continue_ref = continue_image
canvas.menu_ref = menu_image
canvas.game_over_ref = game_over_image
canvas.restart_ref = restart_image
canvas.score_title_ref = score_title_image
canvas.score_board_ref = score_board_image
canvas.medal_refs = medal_images

root.mainloop()
