import tkinter as tk
import platform
import sys
import ctypes

# ==============================================================================
# WINDOWS API SETUP (FOR CLICK-THROUGH FUNCTIONALITY)
# NOTE: This section is mandatory for making the window truly non-clickable.
# If you are NOT on Windows, the window will appear but may block clicks.
# ==============================================================================
if platform.system() == "Windows":
    # Constants required to modify the window style
    GWL_EXSTYLE = -20
    WS_EX_LAYERED = 0x00080000
    WS_EX_TRANSPARENT = 0x00000020

    # Import necessary functions from user32.dll
    try:
        SetWindowLong = ctypes.windll.user32.SetWindowLongW
        GetWindowLong = ctypes.windll.user32.GetWindowLongW
    except AttributeError:
        # Fallback for some Python versions/environments
        print(
            "Warning: Could not load SetWindowLong/GetWindowLong. Click-through may fail."
        )
        SetWindowLong = None
        GetWindowLong = None


class GoOverlay(tk.Tk):
    """
    A non-clickable, transparent, always-on-top overlay window
    designed to help with learning Go.
    """

    def __init__(self):
        super().__init__()
        self.title("Go Learning Overlay")

        # Define window dimensions and position (centered on screen)
        window_width = 400
        window_height = 200
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)

        self.geometry(f"{window_width}x{window_height}+{center_x}+{center_y}")

        # --- Mandatory Overlay Settings ---

        # 1. Remove the standard window title bar/decorations (makes it a pure overlay)
        self.overrideredirect(True)

        # 2. Set the window to be always on top of all other applications
        self.attributes("-topmost", True)

        # 3. Set global transparency (0.0 is invisible, 1.0 is opaque)
        # Reverting to the desired slight transparency (0.85)
        self.attributes("-alpha", 0.85)

        # DEBUGGING CHANGE: Add a bright, thick border to ensure the window is seen
        self.config(highlightbackground="#4CAF50", highlightthickness=5)

        # --- Apply Click-Through (Windows-Specific) ---
        if platform.system() == "Windows":
            # Set the window background color
            self.configure(bg="#333333")

            # CRITICAL FIX: Use -transparentcolor to force the window into a
            # layered state, which is necessary for SetWindowLong to enable click-through.
            # Setting it to the background color effectively makes the whole window layered.
            self.wm_attributes("-transparentcolor", "#333333")

            # Now call the Windows API function to apply the click-through style
            if SetWindowLong and GetWindowLong:
                self.make_click_through_windows()
            else:
                print("Warning: Required ctypes functions failed to load.")

        else:
            # Non-Windows platforms
            self.configure(bg="#333333")
            print("Note: Click-through functionality is not guaranteed on this OS.")

        # --- Overlay Content ---
        self.label = tk.Label(
            self,
            text="Go Strategy Tip:\nFocus on Corner, Side, then Center!",
            font=("Inter", 14, "bold"),
            fg="#4CAF50",  # Bright green text
            bg="#333333",
            pady=15,
        )
        self.label.pack(expand=True, fill="both")

        # Add a close hint
        self.hint_label = tk.Label(
            self,
            text="Press ESC to close | Change text in Python script to update tips.",
            font=("Inter", 10),
            fg="#AAAAAA",
            bg="#333333",
        )
        self.hint_label.pack(side="bottom", pady=5)

        # Bind the Escape key to close the window
        self.bind("<Escape>", lambda e: self.destroy())

        # --- VISIBILITY FIX: Force window to front and focus after a slight delay ---
        # This is kept to ensure the window manager doesn't hide the borderless window.
        self.after(50, self.lift)
        self.after(50, self.focus_force)

        # DEBUGGING CONFIRMATION
        print(
            "GoOverlay: Window initialized successfully. It should now be visible, 85% opaque, with a thick green border, and click-through."
        )

    def make_click_through_windows(self):
        """
        Calls Windows API functions using ctypes to apply the
        WS_EX_TRANSPARENT style, making the window pass mouse clicks through.
        """
        try:
            hwnd = self.winfo_id()
            current_style = GetWindowLong(hwnd, GWL_EXSTYLE)

            # Apply the transparent style (WS_EX_LAYERED is now handled by -transparentcolor)
            new_style = current_style | WS_EX_TRANSPARENT

            SetWindowLong(hwnd, GWL_EXSTYLE, new_style)
            print("Windows API applied: Overlay is now click-through.")

        except Exception as e:
            print(f"Error applying Windows click-through: {e}")
            print("Ensure you have permissions to modify window properties.")


if __name__ == "__main__":
    # Small check to guide the user on platform limitations
    if platform.system() != "Windows":
        print(f"Running on {platform.system()}. Click-through is not guaranteed.")

    app = GoOverlay()
    app.mainloop()
