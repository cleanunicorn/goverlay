import subprocess
import time
import threading
import queue

def start_leelaz(leelaz_path, weights_path):
    """Starts Leela Zero with progress enabled and returns the process object."""
    cmd = [
        leelaz_path,
        "--gtp",
        "--weights", weights_path,
        '--threads', '8',
        '--noponder',
        "--playouts", "16000",
    ]
    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0
    )
    return process

def read_stderr_in_thread(stderr_stream, output_queue):
    """Target function for the stderr reading thread."""
    while True:
        line_bytes = stderr_stream.readline()
        if not line_bytes:
            break
        line = line_bytes.decode('utf-8').strip()
        if line:
            output_queue.put(line)

def send_command(process, command, progress_queue=None):
    """Sends a command and waits for a response, printing progress from stderr."""
    try:
        command_bytes = (command.strip() + "\n").encode("utf-8")
        process.stdin.write(command_bytes)
        process.stdin.flush()

        response_lines = []
        is_genmove = "genmove" in command.lower()
        
        while True:
            # Check for progress updates if this is a genmove command
            if is_genmove and progress_queue:
                try:
                    progress_line = progress_queue.get(block=False)
                except queue.Empty:
                    pass
            
            # Read from stdout
            line_bytes = process.stdout.readline()
            
            # This is crucial for non-blocking I/O
            if not line_bytes and is_genmove:
                time.sleep(0.01)
                continue

            line = line_bytes.decode("utf-8").strip()
            
            if not line: # Blank line terminates GTP response
                break

            response_lines.append(line)

        # After response, drain any remaining progress messages
        if is_genmove and progress_queue:
            while not progress_queue.empty():
                progress_line = progress_queue.get(block=False)

        return "\n".join(response_lines)
    except IOError as e:
        print(f"Error communicating with Leela Zero: {e}")
        return None

def close_leelaz(process):
    """Closes the Leela Zero process gracefully."""
    send_command(process, "quit")
    process.terminate()
    process.wait(timeout=5)

if __name__ == "__main__":
    LEELAZ_EXE = r"leelazero\leelaz.exe"
    WEIGHTS_FILE = r"leelazero\best-network"

    print("Starting Leela Zero...")
    leelaz_process = start_leelaz(LEELAZ_EXE, WEIGHTS_FILE)
    time.sleep(1)

    # Use a queue and a thread to read progress from stderr
    progress_queue = queue.Queue()
    stderr_thread = threading.Thread(
        target=read_stderr_in_thread, 
        args=(leelaz_process.stderr, progress_queue), 
        daemon=True
    )
    stderr_thread.start()

    print("Setting up board...")
    send_command(leelaz_process, "clear_board")
    send_command(leelaz_process, "komi 7.5")
    send_command(leelaz_process, "play black D4")
    send_command(leelaz_process, "play white P16")
    send_command(leelaz_process, "play black Q4")

    color_to_play = "white"
    print(f"\nRequesting a move for {color_to_play}...")
    move_command = f"genmove {color_to_play}"

    response = send_command(leelaz_process, move_command, progress_queue)
    
    if response:
        lines = response.split("\n")
        best_move = lines[0].lstrip("= ")
        print(f"\nFinal move determined: {best_move}")
    
    print("\nQuitting Leela Zero...")
    close_leelaz(leelaz_process)
    print("Done.")