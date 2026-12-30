"""Automatic Hibernation Application
This application automatically puts the system into hibernation after a specified countdown.""" 

# ========================
#   Nuitka configuration
# ========================

# General
# nuitka-project: --standalone
# nuitka-project: --msvc=latest
# nuitka-project: --lto=no
# nuitka-project: --output-dir=build/nuitka

# Python and plugins
# nuitka-project: --python-flag=no_asserts,no_docstrings
# nuitka-project: --enable-plugin=tk-inter
# nuitka-project: --nofollow-import-to=tkinter.test

# Windows
# nuitka-project: --windows-icon-from-ico=assets/icon.ico
# nuitka-project: --windows-console-mode=disable

# Files
# nuitka-project: --include-data-files=assets/icon.ico=icon.ico

# Application metadata
# nuitka-project: --output-filename=AutoHibernate
# nuitka-project: --product-name="Automatic Hibernation"
# nuitka-project: --company-name=Nieznany237
# nuitka-project: --file-description="Automatic Hibernation"
# nuitka-project: --copyright="© 2026 Nieznany237 (MIT License)"

# Version
# nuitka-project: --file-version=1.13.0
# nuitka-project: --product-version=1.13.0

VERSION = "1.13.0"
RELEASE_DATE = "30.12.2026"

import argparse
import ctypes
import json
import logging
import math
import os
import subprocess
import sys
import time
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

try:
    from hPyT import maximize_minimize_button, corner_radius # https://pypi.org/project/hPyT/
except (ImportError, OSError) as error:
    maximize_minimize_button = None
    corner_radius = None
    hpyT_import_error = error
else:
    hpyT_import_error = None

# $env:AUTOHIBERNATE_DEV = "1" Enabled
# $env:AUTOHIBERNATE_DEV = "0" Disabled
DEV_MODE = os.getenv("AUTOHIBERNATE_DEV", "0") == "1"  # No more accidental hibernations during development lol
LOGGING_LEVEL = "INFO" # INFO, DEBUG, WARNING, ERROR, CRITICAL

# Logger configuration
logging.basicConfig(
    level=getattr(logging, LOGGING_LEVEL),
    format="%(asctime)s - [%(levelname)s] - %(message)s",
    handlers=[
        #logging.FileHandler("AutoHibernate.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

if hpyT_import_error is not None:
    logging.warning(
        "hPyT is unavailable; optional window styling is disabled: %s",
        hpyT_import_error
    )

if DEV_MODE:
    logging.warning("Development mode is enabled and Hibernation call is disabled.")

# Application settings
DEFAULT_HIBERNATION_TIME = 10  # Countdown time to hibernation (in seconds)
KEYBINDS_ENABLED = True  # Set to False to disable keybinds
MAX_HIBERNATION_TIME = 7 * 24 * 60 * 60  # 7 days
DEFAULT_FONT = ("Arial", 13)  # Font used in the application
FOOTER_FONT = ("Arial", 8, "italic")  # Footer font
BUTTON_FONT = ("Arial", 11) # Button font
BUTTON_STYLE = "raised" # Button style
FRAME_STYLE = "groove" # Frame style

def get_windows_version():
    """
    Detect the Windows version.

    Returns:
        str:
            - "Windows_11" for Windows 11 (build >= 22000).
            - "Windows_10" for Windows 10.
            - "Windows_Unknown" for unsupported or unknown versions.
    """
    try:
        ver = sys.getwindowsversion()

        if ver.major == 10 and ver.build >= 22000:
            logging.info("Program running on Windows 11")
            return "Windows_11"

        elif ver.major == 10:
            logging.info("Program running on Windows 10")
            return "Windows_10"

        logging.warning(
            "Unsupported Windows version: %s.%s (Build %s)",
            ver.major,
            ver.minor,
            ver.build
        )
        return "Windows_Unknown"

    except Exception as e:
        logging.error("Could not determine Windows version: %s", e)
        return "Windows_Unknown"

class ArgumentParser(argparse.ArgumentParser):
    """Argument parser that reports errors without a traceback."""

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, f"AutoHibernate: error: {message}\n")


def build_argument_parser():
    parser = ArgumentParser(
        prog="AutoHibernate",
        description="Automatic System Hibernation",
        allow_abbrev=False,
        epilog=(
            "Times are specified in seconds. The default countdown is 10 seconds.\n\n"
            "Examples:\n  AutoHibernate\n  AutoHibernate -t 3600\n  AutoHibernate --time=600"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-t", "--time", metavar="SECONDS", type=int, action="append"
    )
    return parser


def parse_arguments(args=None, default_time=None):
    """Validate CLI arguments and return the effective countdown time."""
    if args is None:
        args = sys.argv[1:]
    elif args and args[0].endswith((".py", "AutoHibernate")):
        args = args[1:]

    namespace = build_argument_parser().parse_args(args)

    # Validate the time argument
    if namespace.time is None:
        return default_time

    # Validate that only one time argument is provided and that it is within the allowed range
    if len(namespace.time) != 1:
        build_argument_parser().error("time may be specified only once")

    # Validate that the time argument is a positive integer and does not exceed the maximum allowed hibernation time
    if namespace.time[0] <= 0:
        build_argument_parser().error("time must be greater than zero")

    # Validate that the time argument does not exceed the maximum allowed hibernation time
    if namespace.time[0] > MAX_HIBERNATION_TIME:
        build_argument_parser().error(
            f"time must not exceed {MAX_HIBERNATION_TIME} seconds [7 days]"
        )
    return namespace.time[0]

@dataclass(frozen=True)
class AppConfig:
    """Validated application settings."""

    hibernation_time: int = DEFAULT_HIBERNATION_TIME
    show_decimal_seconds: bool = False

    def to_json_dict(self):
        """Return the settings using the key names of config.json."""
        return {
            'HIBERNATION_TIME': self.hibernation_time,
            'SHOW_DECIMAL_SECONDS': self.show_decimal_seconds,
        }

def write_default_config(config_file):
    """Create config.json with the default settings."""
    try:
        with open(config_file, 'w', encoding='utf-8') as config:
            json.dump(AppConfig().to_json_dict(), config, indent=4)
    except OSError as error:
        logging.warning(
            "Could not write config.json; using defaults. Error: %s",
            error
        )
        return
    logging.info("Wrote default configuration to %s", config_file)

def backup_invalid_config(config_file):
    """Move an invalid config.json aside. Return True on success."""
    backup_file = f"{config_file}.bak"
    backup_index = 1
    while os.path.exists(backup_file):
        backup_file = f"{config_file}.bak.{backup_index}"
        backup_index += 1

    try:
        os.replace(config_file, backup_file)
    except OSError as error:
        logging.warning(
            "Invalid config.json could not be backed up; "
            "the original file was kept. Error: %s",
            error
        )
        return False

    logging.warning(
        "Invalid config.json moved to %s; recreating defaults.",
        backup_file
    )
    return True

def read_config_data():
    """Return the raw settings from config.json, or an empty dict."""
    appdata = os.getenv("APPDATA")
    if not appdata:
        logging.warning("APPDATA is not set; using default configuration.")
        return {}

    # C:\Users\{USERNAME}\AppData\Roaming\Nieznany237\AutoHibernate
    config_dir = os.path.join(appdata, "Nieznany237", "AutoHibernate")
    config_file = os.path.join(config_dir, "config.json")
    logging.debug("Config file path: %s", config_file)

    try:
        os.makedirs(config_dir, exist_ok=True)
    except OSError as error:
        logging.warning(
            "Could not access config directory; using defaults. Error: %s",
            error
        )
        return {}

    if not os.path.exists(config_file):
        write_default_config(config_file)
        return {}

    try:
        # utf-8-sig also accepts files saved with a BOM
        with open(config_file, 'r', encoding='utf-8-sig') as config:
            data = json.load(config)
        if not isinstance(data, dict):
            raise ValueError("config.json must contain a JSON object")
    except OSError as error:
        logging.warning(
            "Could not read config.json; using defaults. Error: %s",
            error
        )
        return {}
    except ValueError:
        if backup_invalid_config(config_file):
            write_default_config(config_file)
        return {}

    return data

def validate_config(data):
    """Turn raw settings into an AppConfig, replacing invalid values."""
    defaults = AppConfig()
    hib_time = data.get('HIBERNATION_TIME', defaults.hibernation_time)
    show_decimal_seconds = data.get(
        'SHOW_DECIMAL_SECONDS',
        defaults.show_decimal_seconds
    )

    # Validate hib_time
    if type(hib_time) is not int or not 0 < hib_time <= MAX_HIBERNATION_TIME:
        logging.warning("HIBERNATION_TIME is set to %s, which is invalid. Using default value of %d seconds.", hib_time, defaults.hibernation_time)
        hib_time = defaults.hibernation_time

    # Validate show_decimal_seconds
    if not isinstance(show_decimal_seconds, bool):
        logging.warning("SHOW_DECIMAL_SECONDS is set to %s, which is invalid. Using default value of %s.", show_decimal_seconds, defaults.show_decimal_seconds)
        show_decimal_seconds = defaults.show_decimal_seconds

    return AppConfig(hib_time, show_decimal_seconds)

def load_config_from_file():
    """Load configuration values, creating defaults when needed."""
    config = validate_config(read_config_data())
    logging.info("Effective configuration:\n* HIBERNATION_TIME=%s, \n* SHOW_DECIMAL_SECONDS=%s", config.hibernation_time, config.show_decimal_seconds)
    return config

def set_window_icon(root):
    """Set the window icon at runtime."""
    try:
        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            base_dir = os.path.join(base_dir, '..', 'assets')

        icon_path = os.path.join(base_dir, 'icon.ico')

        if not os.path.exists(icon_path):
            icon_path = os.path.join(os.getcwd(), 'icon.ico')

        if os.path.exists(icon_path):
            root.iconbitmap(icon_path)

    except Exception:
        logging.exception("Failed to set app icon")

class AutoHibernateApp:
    """Own the application window, configuration, and countdown lifecycle."""

    def __init__(self, root, hibernation_time=None, config=None):
        self.root = root
        self.dev_mode = DEV_MODE
        self.hibernating = False
        self.time_label = None
        self.progress_bar = None
        self.countdown_after_id = None
        self.countdown_terminated = False
        self._closed = False

        self.root.title(
            "Automatic Hibernation [DEV MODE]"
            if self.dev_mode else "Automatic Hibernation"
        )
        self.root.geometry("310x180+208+208")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        if get_windows_version() == "Windows_11" and corner_radius is not None:
            # round-small, square, round
            try:
                corner_radius.set(self.root, style="round-small")
            except Exception as error:
                logging.warning("Could not set rounded window corners: %s", error)

        if maximize_minimize_button is not None:
            try:
                maximize_minimize_button.hide(self.root)
            except Exception as error:
                logging.warning(
                    "Could not hide the maximize/minimize buttons: %s",
                    error
                )
        if config is None:
            config = load_config_from_file()
        self.hibernation_time = (
            hibernation_time if hibernation_time is not None
            else config.hibernation_time
        )
        self.show_decimal_seconds = config.show_decimal_seconds
        self._build_widgets()

        if not self.check_hibernate_support():
            logging.error("Hibernation is not available on this system.")

            self.time_label.config(text="Hibernation is not available\non this system.")
            self.hibernate_button.config(state="disabled")

            messagebox.showerror(
                "Error",
                "Hibernation is not available on this system.\n"
                "The program will close. Please check if your\n"
                "system supports hibernation.",
                parent=self.root
            )
            self._destroy_root()
            return

        self.countdown()

    def _build_widgets(self):
        self.root.after(100, self.root.focus_force)

        # Delay keybinds briefly to prevent accidental activation during startup.
        if KEYBINDS_ENABLED:
            self.root.after(600, self._bind_keybinds)

        set_window_icon(self.root) 

        main_app_frame = tk.LabelFrame(
            self.root,
            width=300,
            height=150,
            relief=FRAME_STYLE
        )
        main_app_frame.pack_propagate(False)
        main_app_frame.pack(padx=10, pady=10)

        self.time_label = tk.Label(
            main_app_frame,
            text=f"System will hibernate in\n{self.hibernation_time} seconds",
            font=DEFAULT_FONT
        )
        self.time_label.pack(pady=5)

        self.progress_bar = ttk.Progressbar(
            main_app_frame,
            maximum=100,
            length=240,
            mode="determinate"
        )
        self.progress_bar.pack(pady=10)

        button_frame = tk.Frame(main_app_frame)
        button_frame.pack(pady=0, side=tk.BOTTOM, fill=tk.X)
        button_frame.grid_columnconfigure(0, weight=1, uniform="buttons")
        button_frame.grid_columnconfigure(1, weight=1, uniform="buttons")

        self.cancel_button = tk.Button(
            button_frame, text="Cancel", font=BUTTON_FONT,
            width=15,
            height=2,
            relief=BUTTON_STYLE,
            borderwidth=2,
            command=self.on_closing
        )
        self.cancel_button.grid(row=0, column=0, sticky="ew", padx=(3, 1), pady=(0, 3))

        self.hibernate_button = tk.Button(
            button_frame, text="Hibernate Now", font=BUTTON_FONT,
            width=17,
            height=2,
            relief=BUTTON_STYLE,
            borderwidth=2,
            command=self.hibernate_system_call
        )
        self.hibernate_button.grid(row=0, column=1, sticky="ew", padx=(1, 3), pady=(0, 3))

        version_label = tk.Label(
            self.root,
            text=f"Release {VERSION} ({RELEASE_DATE}) | by @Nieznany237",
            font=FOOTER_FONT,
            fg="#7E7E7E",
            anchor="se",
            justify="right"
        )
        version_label.place(relx=1.0, rely=1.0, anchor="se", x=-8, y=0)

    def _bind_keybinds(self):
        self.root.bind("<Escape>", self.on_escape)
        self.root.bind("<Return>", self.on_return)
        if self.dev_mode:
            self.root.bind("<Control-d>", self.terminate_countdown)

    def _destroy_root(self):
        if self._closed:
            return
        self._closed = True
        self.root.destroy()

    def check_hibernate_support(self):
        """Check whether Windows allows hibernation."""
        try:
            hibernate_check = ctypes.WinDLL("powrprof.dll").IsPwrHibernateAllowed
            hibernate_check.argtypes = []
            hibernate_check.restype = ctypes.c_ubyte
            supported = bool(hibernate_check())
        except (AttributeError, OSError):
            logging.exception("Error checking hibernation support")
            supported = False

        logging.info("Hibernation supported: %s", supported)
        return supported

    def hibernate_system_call(self):
        """Request system hibernation and close the application."""
        if self.hibernating:
            return
        self.hibernating = True

        logging.info("Calling system hibernation")

        self.terminate_countdown()
        # The reason for the extra spaces is to force the label text to overwrite prevous text and avoid visual.
        self.time_label.config(text="         Hibernating...         \n")
        self.cancel_button.config(state="disabled")
        self.hibernate_button.config(state="disabled")

        self.root.update_idletasks()
        # self.root.update() # refresh the GUI to show the "Hibernating..." message before the system call

        # Handle development mode: skip actual hibernation call
        if self.dev_mode:
            
            logging.info("| Hibernation call is disabled (DEV_MODE=True). Skipping system call. |")
            self._destroy_root()
            return

        # Use subprocess to call the shutdown command for hibernation
        try:
            shutdown_executable = os.path.join(
                os.environ["SystemRoot"],
                "System32",
                "shutdown.exe"
            )
            subprocess.run(
                [shutdown_executable, "/h"],
                check=True,
                capture_output=True,
                text=True,
                encoding="oem",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW
            )
        except subprocess.CalledProcessError as error:
            reason = (error.stderr or error.stdout or "").strip() or "No details provided."
            error_message = (
                "Windows could not enter hibernation.\n"
                f"The shutdown command exited with code {error.returncode}.\n\n"
                "Hibernation may be disabled or unavailable. Check Windows "
                "Power Options and make sure hibernation is enabled.\n\n"
                f"Reason: {reason}"
            )
            logging.error(
                "Hibernation request failed with exit code %s: %s",
                error.returncode,
                reason
            )
            messagebox.showerror(
                "Hibernation Failed",
                error_message,
                parent=self.root
            )
        except Exception as error:
            error_message = (
                "The hibernation request could not be started.\n\n"
                f"Technical details: {error}"
            )
            logging.exception("An unexpected error occurred while attempting to hibernate")
            messagebox.showerror(
                "Hibernation Failed",
                error_message,
                parent=self.root
            )
        finally:
            self._destroy_root()

    def on_closing(self):
        """Stop pending countdown work and close the window."""
        if self.hibernating:   # hibernation already committed; ignore Cancel / Esc / X
            return
        logging.info("Window closing event triggered.")
        self.terminate_countdown()
        self._destroy_root()

    def on_return(self, _event):
        del _event
        self.hibernate_system_call()

    def on_escape(self, _event):
        del _event
        self.on_closing()

    def terminate_countdown(self, _event=None):
        """Stop the countdown."""
        self.countdown_terminated = True
        if self.countdown_after_id is not None:
            self.root.after_cancel(self.countdown_after_id)
            self.countdown_after_id = None
            self.time_label.config(text="Countdown terminated\n")
            # self.progress_bar["value"] = 100
            logging.info("Countdown terminated.")
        else:
            logging.debug("No countdown scheduled to cancel.")

    def countdown(self):
        """Update the UI only when something visible is due to change."""
        total_time = self.hibernation_time
        label_step = 0.1 if self.show_decimal_seconds else 1.0
        last_tick = time.monotonic()
        deadline = last_tick + total_time
        last_text = None

        def update_time():
            nonlocal last_text, last_tick
            self.countdown_after_id = None
            if self.countdown_terminated:
                return

            now = time.monotonic()
            missed_interval = now - last_tick
            if missed_interval > 5:
                self.countdown_terminated = True
                self.time_label.config(text="Countdown terminated\n")
                logging.warning(
                    "Countdown update was delayed by %.1f seconds; "
                    "terminating to prevent immediate hibernation.",
                    missed_interval
                )
                return
            last_tick = now

            remaining_time = max(deadline - now, 0)
            if remaining_time == 0:
                self.progress_bar["value"] = 100
                self.hibernate_system_call()
                return

            time_elapsed = total_time - remaining_time

            # Round up to the next label step (1 s or 0.1 s)
            units = math.ceil(remaining_time / label_step)
            if self.show_decimal_seconds:
                value = f"{units * label_step:.1f}"
            else:
                value = str(units)

            text = f"System will hibernate in\n{value} seconds"
            if text != last_text:
                self.time_label.config(text=text)
                last_text = text

            self.progress_bar["value"] = (time_elapsed / total_time) * 100

            # Sleep until the label or the progress bar next changes
            width = self.progress_bar.winfo_width()
            if width <= 1:  # not drawn yet
                width = 240
            seconds_per_pixel = total_time / width
            next_pixel = seconds_per_pixel - (time_elapsed % seconds_per_pixel)
            next_label = remaining_time - (units - 1) * label_step
            delay = min(next_pixel, next_label, remaining_time)

            # The 16 ms minimum limits updates to about 60 per second
            update_interval_ms = max(16, math.ceil(delay * 1000))
            logging.debug(
                "Countdown UI update scheduled every %.1f ms (%.1f updates/second).",
                update_interval_ms,
                1000 / update_interval_ms,
            )
            self.countdown_after_id = self.root.after(
                update_interval_ms,
                update_time
            )
        
        update_time()

def main():
    """Create the application and start the Tk event loop."""
    try:
        requested_time = parse_arguments()
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 2

    config = load_config_from_file()
    if os.name != "nt":
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Unsupported operating system",
            "This application can only run on Windows.",
        )
        root.destroy()
        raise SystemExit(1)

    root = tk.Tk()
    AutoHibernateApp(root, requested_time, config=config)
    root.mainloop()

if __name__ == "__main__":
    raise SystemExit(main())