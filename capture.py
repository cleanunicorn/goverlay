import pygetwindow as gw
import pyautogui
import time
import os
import time
import cv2 as cv
import numpy as np
import queue
import threading
from leela import start_leelaz, send_command, close_leelaz, read_stderr_in_thread

# --- Prerequisites ---
# Before running this script, you must install the required libraries:
# pip install pygetwindow pyautogui Pillow


def capture_window_by_title(
    window_title: str, output_filename: str = "captured_image.png"
) -> bool:
    """
    Finds a window by its title, activates it (brings it to the front),
    captures its content based on its screen coordinates, and saves the image.

    Args:
        window_title (str): The exact or partial title of the window to capture
                            (e.g., "Notepad", "Chrome").
        output_filename (str): The name of the file to save the captured image to.
    """
    try:
        # 1. Find the window
        print(f"Searching for window with title: '{window_title}'...")

        # This function returns a list of windows matching the title (partial match works)
        windows = gw.getWindowsWithTitle(window_title)

        if not windows:
            print(f"Error: No window found containing the title '{window_title}'.")
            print("Please ensure the target application is running.")
            print("\n--- Available window titles ---")
            for title in gw.getAllTitles():
                if title:  # Filter out empty titles
                    print(f"- {title}")
            print("-----------------------------\n")
            return False

        # Use the first matching window found
        window = windows[0]
        print(f"Found window: '{window.title}'")

        # 2. Activate and focus the window
        # This helps ensure the correct content is visible for the capture
        if not window.isMaximized and not window.isMinimized:
            # Note: window.activate() might cause the script to run slower on some systems.
            window.activate()
            # Give the system a moment to focus the window
            time.sleep(0.5)

        # 3. Get the bounding box coordinates (left, top, width, height)
        # We use window.left, top, width, height to define the capture region.
        # To capture only a *part* of the window (a crop), you must manually adjust
        # these values. Example for a 400x300 area starting 50px right and 100px down:

        # Example for capturing the whole window:
        capture_region = (window.left, window.top, window.width, window.height)

        # Example for cropping (uncomment and replace the above line to use this):
        crop_x_offset = 17
        crop_y_offset = 158
        crop_width = 634
        crop_height = 634
        capture_region = (
            window.left + crop_x_offset,
            window.top + crop_y_offset,
            crop_width,
            crop_height,
        )

        # 4. Capture the screen region using pyautogui
        # print(f"Capturing region: {capture_region}...")
        image = pyautogui.screenshot(region=capture_region)

        # 5. Save the image
        image.save(output_filename)

        # print(
        #     f"\nSuccess! Window content saved to '{os.path.abspath(output_filename)}'"
        # )
        return True

    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        print(
            "Please check your window title and ensure required libraries are installed."
        )
        return False


# --- Configuration ---

# Set the title of the window you want to capture.
# IMPORTANT: This must be an exact or partial match of a currently open window's title bar.
TARGET_WINDOW_TITLE = "Your move"

# Set the output file name.
OUTPUT_FILE = "captured_window_part.png"


def find_stones(board, stone) -> list[tuple[int, int]]:
    stones = []
    stones_found = cv.matchTemplate(board, stone, cv.TM_CCOEFF_NORMED)
    threshold = 0.8
    loc_x, loc_y = np.where(stones_found >= threshold)
    rectangles = []
    for (x, y) in zip(loc_x, loc_y):
        rectangles.append([int(x), int(y), 31, 31])
        # duplicate in case a single one is found
        rectangles.append([int(x), int(y), 31, 31])

    # Group to remove duplicates
    rectangles, weights = cv.groupRectangles(rectangles, 1, 0.2)   

    return rectangles 

def coord_to_gtp(coords: tuple[int, int]) -> str:
    columns = "ABCDEFGHJKLMNOPQRST"
    x, y = coords
    letter_index = y // 30
    number_index = (x - 28) // 30
    return f"{columns[letter_index]}{19 - number_index}"

def rect_to_gtp(rects: list[tuple[int, int, int, int]]) -> list[str]:
    return [coord_to_gtp((x, y)) for (x, y, w, h) in rects]

def process_board(board_snapshot: str):
    board = cv.imread(board_snapshot)
    black = cv.imread("stones/black.png")
    black_last = cv.imread("stones/black-last.png")
    white = cv.imread("stones/white.png")
    white_last = cv.imread("stones/white-last.png")

    blacks = find_stones(board, black)
    whites = find_stones(board, white)
    black_new = find_stones(board, black_last)
    white_new = find_stones(board, white_last)

    return {
        'blacks': rect_to_gtp(blacks),
        'whites': rect_to_gtp(whites),
        'black_new': rect_to_gtp(black_new),
        'white_new': rect_to_gtp(white_new),
    }

def log_move(move):
    with open('match.log', 'a') as f:
        f.write(move + "\n")

def read_board():
    captured = capture_window_by_title(TARGET_WINDOW_TITLE, OUTPUT_FILE)
    board = process_board(OUTPUT_FILE)
    return board

LEELAZ_EXE = r"leelazero\leelaz.exe"
WEIGHTS_FILE = r"leelazero\best-network"

# --- Execute ---
if __name__ == "__main__":
    print("Starting Leela Zero...")
    leelaz_process = start_leelaz(LEELAZ_EXE, WEIGHTS_FILE)
    time.sleep(3)

    # Use a queue and a thread to read progress from stderr
    progress_queue = queue.Queue()
    stderr_thread = threading.Thread(
        target=read_stderr_in_thread, 
        args=(leelaz_process.stderr, progress_queue), 
        daemon=True
    )
    stderr_thread.start()

    # 
    board = read_board()

    # Set initial board
    send_command(leelaz_process, 'clear_command')
    send_command(leelaz_process, 'komi 7.5')
    for stone in board['blacks']:
        send_command(leelaz_process, f"play black {stone}")
        log_move(f"black {stone}")

    for stone in board['whites']:
        send_command(leelaz_process, f"play black {stone}")
        log_move(f"white {stone}")

    previous_move = ''
    generate_move_for = ''

    while True:
        print('Sleeping')
        time.sleep(5)

        board = read_board()
        # for stone in board['blacks']:
        #     send_command(leelaz_process, f"play black {stone}")
        #     # log_move(f"black {stone}")

        # for stone in board['whites']:
        #     send_command(leelaz_process, f"play black {stone}")
        #     # log_move(f"white {stone}")        

        # Get last move
        if len(board['black_new']) > 0:
            stone = board['black_new'][0]
            last_move = f"black {stone}"
            next_player = 'white'

        if len(board['white_new']) > 0:
            stone = board['white_new'][0]
            last_move = f"white {stone}"
            next_player = 'black'    

        if generate_move_for == '':
            generate_move_for = next_player

        if previous_move != last_move:
            print(f'New move detected: {last_move}')
            send_command(leelaz_process, f"play {last_move}")
            log_move(f"{last_move}")
            previous_move = last_move

            if generate_move_for == next_player:
                print(f"Generating new move for {next_player}")
                generated_move = send_command(leelaz_process, f"genmove {next_player}", progress_queue)

                if generated_move:
                    lines = generated_move.split("\n")
                    best_move = lines[0].lstrip("= ")
                    log_move(f"{generate_move_for} {best_move}")
                    print(f"\nFinal move determined: {best_move}") 