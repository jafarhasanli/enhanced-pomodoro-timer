from __future__ import annotations

import json
import os
import platform
import random
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd
import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from tkinter import ttk, messagebox, scrolledtext

import matplotlib.pyplot as plt

try:
    from plyer import notification as plyer_notification
except Exception:
    plyer_notification = None


@dataclass
class AppPaths:
    base_dir: Path
    db_file: Path
    settings_file: Path
    distractions_file: Path
    notification_sound: Optional[Path]
    complete_sound: Optional[Path]


def resolve_app_paths() -> AppPaths:
    """
    Resolve file paths robustly whether the app is run from project root,
    from src/, or from a packaged executable.
    """
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent

    # Candidate roots in priority order
    candidates = [
        project_root,
        Path.cwd(),
        script_dir,
    ]

    def first_existing(*relative_candidates: str) -> Optional[Path]:
        for root in candidates:
            for rel in relative_candidates:
                p = root / rel
                if p.exists():
                    return p
        return None

    db_file = first_existing("pomodoro_data.db") or (project_root / "pomodoro_data.db")
    settings_file = first_existing("pomodoro_settings.json") or (project_root / "pomodoro_settings.json")
    distractions_file = first_existing("distractions_log.json") or (project_root / "distractions_log.json")

    notification_sound = first_existing(
        "notification.wav",
        "assets/notification.wav",
        "src/assets/notification.wav",
    )
    complete_sound = first_existing(
        "complete.wav",
        "assets/complete.wav",
        "src/assets/complete.wav",
    )

    return AppPaths(
        base_dir=project_root,
        db_file=db_file,
        settings_file=settings_file,
        distractions_file=distractions_file,
        notification_sound=notification_sound,
        complete_sound=complete_sound,
    )


class EnhancedPomodoro:
    def __init__(
        self,
        db_file: Optional[str | Path] = None,
        settings_file: Optional[str | Path] = None,
        distractions_file: Optional[str | Path] = None,
        notification_sound: Optional[str | Path] = None,
        complete_sound: Optional[str | Path] = None,
        enable_notifications: bool = True,
    ):
        paths = resolve_app_paths()

        # Configuration defaults
        self.work_duration = 1500
        self.short_break = 300
        self.long_break = 900
        self.session_count = 0
        self.daily_goal = 8
        self.weekly_goal = 40

        # File paths
        self.db_file = str(Path(db_file) if db_file else paths.db_file)
        self.settings_file = str(Path(settings_file) if settings_file else paths.settings_file)
        self.distractions_file = str(Path(distractions_file) if distractions_file else paths.distractions_file)

        # Sound files
        self.notification_sound_file = Path(notification_sound) if notification_sound else paths.notification_sound
        self.complete_sound_file = Path(complete_sound) if complete_sound else paths.complete_sound

        # State
        self.is_running = False
        self.current_session_type: Optional[str] = None
        self.remaining_time = 0
        self.start_time: Optional[datetime] = None
        self.distractions: list[dict] = []
        self.current_theme = "dark"
        self.current_sound = "classic"
        self.enable_notifications = enable_notifications

        # GUI state
        self.root: Optional[tk.Tk] = None
        self.session_label = None
        self.timer_label = None
        self.progress_bar = None
        self.start_btn = None
        self.pause_btn = None
        self.resume_btn = None
        self.stop_btn = None
        self.stats_label = None
        self.quote_label = None

        # Motivational content
        self.motivational_quotes = [
            "Every great achievement begins with the decision to try! 🌟",
            "Productivity is never an accident. It's the result of commitment to excellence! 💪",
            "Small daily improvements are the key to staggering long-term results! 📈",
            "Your focus determines your reality! 🎯",
            "Don't watch the clock; do what it does. Keep going! ⏰",
            "The way to get started is to quit talking and begin doing! 🚀",
            "You're doing amazing! Keep pushing forward! 🔥",
            "Every pomodoro session brings you closer to your goals! 🎯",
            "Consistency is the key to mastery! 🔑",
            "Your future self will thank you for this! 🙏",
        ]

        self.advice_low_productivity = [
            "Try breaking down tasks into smaller, manageable chunks.",
            "Consider eliminating distractions during work sessions.",
            "Make sure you're taking proper breaks to avoid burnout.",
            "Set clear goals before each work session.",
            "Try the 2-minute rule: if it takes less than 2 minutes, do it now.",
            "Use website blockers during focus sessions.",
            "Try working in a different environment.",
            "Review your goals to regain motivation.",
        ]

        self.sound_options = {
            "classic": "Classic Beep",
            "chime": "Gentle Chime",
            "bell": "School Bell",
            "digital": "Digital Beep",
            "none": "No Sound",
        }

        self.setup_database()
        self.load_settings()
        self.load_distractions()

    # ----------------------------
    # Helpers
    # ----------------------------
    def _safe_widget_config(self, widget, **kwargs) -> None:
        try:
            if widget is not None:
                widget.config(**kwargs)
        except Exception:
            pass

    def _ensure_parent_dir(self, file_path: str | Path) -> None:
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)

    def _show_info(self, title: str, message: str) -> None:
        if self.root:
            messagebox.showinfo(title, message)
        else:
            print(f"[INFO] {title}: {message}")

    def _show_warning(self, title: str, message: str) -> None:
        if self.root:
            messagebox.showwarning(title, message)
        else:
            print(f"[WARNING] {title}: {message}")

    def _show_error(self, title: str, message: str) -> None:
        if self.root:
            messagebox.showerror(title, message)
        else:
            print(f"[ERROR] {title}: {message}")

    # ----------------------------
    # Persistence
    # ----------------------------
    def setup_database(self) -> None:
        self._ensure_parent_dir(self.db_file)
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time DATETIME,
                end_time DATETIME,
                session_type TEXT NOT NULL,
                duration INTEGER NOT NULL,
                productivity_rating INTEGER,
                notes TEXT,
                distractions_count INTEGER DEFAULT 0
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL,
                goal_type TEXT NOT NULL,
                target INTEGER NOT NULL,
                achieved INTEGER NOT NULL DEFAULT 0,
                UNIQUE(date, goal_type)
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS team_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                session_date DATETIME,
                session_count INTEGER,
                productivity_rating REAL
            )
            """
        )

        conn.commit()
        conn.close()

    def load_settings(self) -> None:
        try:
            path = Path(self.settings_file)
            if not path.exists():
                return

            with path.open("r", encoding="utf-8") as f:
                settings = json.load(f)

            self.work_duration = int(settings.get("work_duration", self.work_duration))
            self.short_break = int(settings.get("short_break", self.short_break))
            self.long_break = int(settings.get("long_break", self.long_break))
            self.daily_goal = int(settings.get("daily_goal", self.daily_goal))
            self.weekly_goal = int(settings.get("weekly_goal", self.weekly_goal))
            self.current_theme = str(settings.get("theme", self.current_theme))
            self.current_sound = str(settings.get("sound", self.current_sound))
        except Exception as e:
            print(f"Error loading settings: {e}")

    def save_settings(self) -> None:
        settings = {
            "work_duration": self.work_duration,
            "short_break": self.short_break,
            "long_break": self.long_break,
            "daily_goal": self.daily_goal,
            "weekly_goal": self.weekly_goal,
            "theme": self.current_theme,
            "sound": self.current_sound,
        }

        try:
            self._ensure_parent_dir(self.settings_file)
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")

    def load_distractions(self) -> None:
        try:
            path = Path(self.distractions_file)
            if not path.exists():
                self.distractions = []
                return

            with path.open("r", encoding="utf-8") as f:
                content = f.read().strip()
                self.distractions = json.loads(content) if content else []
        except Exception as e:
            print(f"Error loading distractions: {e}")
            self.distractions = []

    def save_distractions(self) -> None:
        try:
            self._ensure_parent_dir(self.distractions_file)
            with open(self.distractions_file, "w", encoding="utf-8") as f:
                json.dump(self.distractions, f, indent=4)
        except Exception as e:
            print(f"Error saving distractions: {e}")

    # ----------------------------
    # Notifications / sound
    # ----------------------------
    def play_sound(self, sound_type: str = "notification") -> None:
        if self.current_sound == "none":
            return

        sound_file = None
        if sound_type == "notification":
            sound_file = self.notification_sound_file
        elif sound_type == "complete":
            sound_file = self.complete_sound_file

        if not sound_file or not Path(sound_file).exists():
            return

        try:
            sound_file_str = str(sound_file)

            if platform.system() == "Windows":
                import winsound  # type: ignore
                winsound.PlaySound(sound_file_str, winsound.SND_FILENAME | winsound.SND_ASYNC)
            elif platform.system() == "Darwin":
                os.system(f'afplay "{sound_file_str}" >/dev/null 2>&1 &')
            else:
                os.system(f'aplay "{sound_file_str}" >/dev/null 2>&1 || paplay "{sound_file_str}" >/dev/null 2>&1 || true')
        except Exception as e:
            print(f"Sound error: {e}")

    def send_notification(self, title: str, message: str, timeout: int = 5, play_sound_too: bool = True) -> None:
        if not self.enable_notifications:
            if play_sound_too:
                self.play_sound("notification")
            return

        try:
            if plyer_notification is not None:
                plyer_notification.notify(
                    title=title,
                    message=message,
                    timeout=timeout,
                    app_name="Enhanced Pomodoro",
                )
            else:
                print(f"[NOTIFICATION] {title}: {message}")

            if play_sound_too:
                self.play_sound("notification")
        except Exception as e:
            print(f"Notification error: {e}")

    # ----------------------------
    # Core logic
    # ----------------------------
    def format_time(self, seconds: int) -> str:
        minutes = max(0, seconds) // 60
        secs = max(0, seconds) % 60
        return f"{minutes:02d}:{secs:02d}"

    def log_session(
        self,
        session_type: str,
        duration: int,
        productivity_rating: Optional[int] = None,
        notes: str = "",
        distractions_count: int = 0,
    ) -> None:
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()

        end_time = datetime.now()
        start_time = end_time - timedelta(seconds=duration)

        cursor.execute(
            """
            INSERT INTO sessions (
                start_time, end_time, session_type, duration,
                productivity_rating, notes, distractions_count
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                start_time.isoformat(sep=" "),
                end_time.isoformat(sep=" "),
                session_type,
                duration,
                productivity_rating,
                notes,
                distractions_count,
            ),
        )

        conn.commit()
        conn.close()

    def log_distraction(self, distraction_type: str, description: str) -> None:
        distraction = {
            "timestamp": datetime.now().isoformat(),
            "type": distraction_type,
            "description": description,
            "session_count": self.session_count,
        }
        self.distractions.append(distraction)
        self.save_distractions()

    def ask_productivity(self) -> dict:
        """
        GUI popup if GUI exists, otherwise return a safe default for headless/test mode.
        """
        if not self.root:
            return {"rating": 3, "notes": ""}

        result = {"rating": None, "notes": ""}

        def submit_rating() -> None:
            try:
                result["rating"] = rating_var.get()
                result["notes"] = notes_text.get("1.0", tk.END).strip()
                popup.destroy()
            except Exception as e:
                print(f"Error submitting rating: {e}")

        popup = tk.Toplevel(self.root)
        popup.title("Session Feedback")
        popup.geometry("400x300")
        popup.configure(bg="#2c3e50")
        popup.resizable(False, False)
        popup.transient(self.root)
        popup.grab_set()

        tk.Label(
            popup,
            text="How productive were you this session?",
            bg="#2c3e50",
            fg="white",
            font=("Arial", 12, "bold"),
        ).pack(pady=20)

        rating_frame = tk.Frame(popup, bg="#2c3e50")
        rating_frame.pack(pady=10)

        rating_var = tk.IntVar(value=3)

        for i in range(1, 6):
            tk.Radiobutton(
                rating_frame,
                text=str(i),
                variable=rating_var,
                value=i,
                bg="#2c3e50",
                fg="white",
                selectcolor="#34495e",
                font=("Arial", 10),
            ).pack(side=tk.LEFT, padx=10)

        scale_frame = tk.Frame(popup, bg="#2c3e50")
        scale_frame.pack(pady=5)

        tk.Label(scale_frame, text="1 (Low)", bg="#2c3e50", fg="#bdc3c7", font=("Arial", 8)).pack(side=tk.LEFT)
        tk.Label(scale_frame, text="5 (High)", bg="#2c3e50", fg="#bdc3c7", font=("Arial", 8)).pack(side=tk.RIGHT)

        tk.Label(
            popup,
            text="Notes (optional):",
            bg="#2c3e50",
            fg="white",
            font=("Arial", 10),
        ).pack(pady=(20, 5))

        notes_text = scrolledtext.ScrolledText(
            popup,
            height=4,
            width=40,
            bg="#34495e",
            fg="white",
            insertbackground="white",
        )
        notes_text.pack(pady=5, padx=20)

        submit_btn = tk.Button(
            popup,
            text="Submit",
            command=submit_rating,
            bg="#27ae60",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            height=2,
        )
        submit_btn.pack(pady=20)

        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
        y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
        popup.geometry(f"+{x}+{y}")

        self.root.wait_window(popup)
        if result["rating"] is None:
            result["rating"] = 3
        return result

    def get_motivational_message(self, productivity_score: Optional[int] = None) -> str:
        if productivity_score is None or productivity_score >= 4:
            return random.choice(self.motivational_quotes)
        advice = random.choice(self.advice_low_productivity)
        return f"Room for improvement! 💡 Remember: {advice}"

    def get_progress_data(self, period: str = "daily") -> pd.DataFrame:
        conn = sqlite3.connect(self.db_file)

        if period == "daily":
            query = "SELECT * FROM sessions WHERE date(start_time) = date('now')"
        elif period == "weekly":
            query = "SELECT * FROM sessions WHERE date(start_time) >= date('now', '-7 days')"
        elif period == "monthly":
            query = "SELECT * FROM sessions WHERE strftime('%Y-%m', start_time) = strftime('%Y-%m', 'now')"
        else:
            conn.close()
            raise ValueError("period must be one of: daily, weekly, monthly")

        df = pd.read_sql_query(query, conn)
        conn.close()

        if "session_type" not in df.columns:
            df["session_type"] = pd.Series(dtype="object")
        return df

    # ----------------------------
    # Analysis UI
    # ----------------------------
    def generate_analysis(self, period: str = "weekly") -> None:
        df = self.get_progress_data(period)

        if df.empty:
            self._show_info("No Data", f"No session data available for {period} analysis.")
            return

        if not self.root:
            print(df.head())
            return

        analysis_window = tk.Toplevel(self.root)
        analysis_window.title(f"Productivity Analysis - {period.capitalize()}")
        analysis_window.geometry("1000x700")
        analysis_window.configure(bg="#2c3e50")

        total_sessions = len(df)
        work_sessions = len(df[df["session_type"] == "work"])
        total_work_time = df[df["session_type"] == "work"]["duration"].sum() / 3600

        if "productivity_rating" in df.columns and df["productivity_rating"].notna().any():
            avg_productivity = df["productivity_rating"].mean()
            productivity_sessions = df["productivity_rating"].notna().sum()
        else:
            avg_productivity = 0
            productivity_sessions = 0

        stats_frame = tk.Frame(analysis_window, bg="#34495e", relief=tk.RAISED, bd=2)
        stats_frame.pack(pady=10, padx=20, fill=tk.X)

        stats_text = (
            f"{period.upper()} ANALYSIS SUMMARY:\n\n"
            f"Total Sessions: {total_sessions}\n"
            f"Work Sessions: {work_sessions}\n"
            f"Total Work Time: {total_work_time:.2f} hours\n"
        )
        if productivity_sessions > 0:
            stats_text += f"Average Productivity: {avg_productivity:.1f}/5\n"
            stats_text += f"Rated Sessions: {productivity_sessions}"

        tk.Label(
            stats_frame,
            text=stats_text,
            bg="#34495e",
            fg="white",
            font=("Arial", 11),
            justify=tk.LEFT,
        ).pack(pady=10, padx=10)

        self.create_analysis_charts(analysis_window, df)

    def create_analysis_charts(self, parent: tk.Toplevel, df: pd.DataFrame) -> None:
        try:
            notebook = ttk.Notebook(parent)
            notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

            trend_frame = ttk.Frame(notebook)
            notebook.add(trend_frame, text="Productivity Trends")

            if "productivity_rating" in df.columns and df["productivity_rating"].notna().any():
                fig1, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

                productive_df = df[df["productivity_rating"].notna()].copy()
                dates = pd.to_datetime(productive_df["start_time"])
                ax1.plot(dates, productive_df["productivity_rating"], marker="o", linewidth=2)
                ax1.set_title("Productivity Trend", fontsize=12, fontweight="bold")
                ax1.set_xlabel("Date")
                ax1.set_ylabel("Productivity Rating (1-5)")
                ax1.set_ylim(0.5, 5.5)
                ax1.grid(True, alpha=0.3)
                ax1.tick_params(axis="x", rotation=45)

                productive_df["productivity_rating"].value_counts().sort_index().plot(kind="bar", ax=ax2)
                ax2.set_title("Productivity Distribution", fontsize=12, fontweight="bold")
                ax2.set_xlabel("Productivity Rating")
                ax2.set_ylabel("Number of Sessions")

                plt.tight_layout()
                canvas1 = FigureCanvasTkAgg(fig1, trend_frame)
                canvas1.draw()
                canvas1.get_tk_widget().pack(fill=tk.BOTH, expand=True)

            time_frame = ttk.Frame(notebook)
            notebook.add(time_frame, text="Time Analysis")

            fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

            session_counts = df["session_type"].value_counts()
            if not session_counts.empty:
                ax1.pie(session_counts.values, labels=session_counts.index, autopct="%1.1f%%", startangle=90)
            ax1.set_title("Session Distribution", fontsize=12, fontweight="bold")

            work_df = df[df["session_type"] == "work"].copy()
            if not work_df.empty:
                work_df["date"] = pd.to_datetime(work_df["start_time"]).dt.date
                daily_work = work_df.groupby("date")["duration"].sum() / 3600

                if len(daily_work) > 1:
                    ax2.plot(daily_work.index, daily_work.values, marker="o", linewidth=2)
                    ax2.set_xlabel("Date")
                    ax2.set_ylabel("Work Hours")
                    ax2.grid(True, alpha=0.3)
                    ax2.tick_params(axis="x", rotation=45)
                else:
                    ax2.text(
                        0.5,
                        0.5,
                        "Not enough data\nfor trend analysis",
                        ha="center",
                        va="center",
                        transform=ax2.transAxes,
                        fontsize=12,
                    )
            ax2.set_title("Daily Work Hours", fontsize=12, fontweight="bold")

            plt.tight_layout()
            canvas2 = FigureCanvasTkAgg(fig2, time_frame)
            canvas2.draw()
            canvas2.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        except Exception as e:
            self._show_error("Error", f"Could not generate charts: {e}")

    # ----------------------------
    # GUI
    # ----------------------------
    def show_distraction_log(self) -> None:
        if not self.root:
            return

        distraction_window = tk.Toplevel(self.root)
        distraction_window.title("Log Distraction")
        distraction_window.geometry("400x300")
        distraction_window.configure(bg="#2c3e50")
        distraction_window.resizable(False, False)

        tk.Label(
            distraction_window,
            text="Log a Distraction",
            bg="#2c3e50",
            fg="white",
            font=("Arial", 14, "bold"),
        ).pack(pady=20)

        type_frame = tk.Frame(distraction_window, bg="#2c3e50")
        type_frame.pack(pady=10)

        tk.Label(type_frame, text="Type:", bg="#2c3e50", fg="white", font=("Arial", 10)).pack(side=tk.LEFT)

        type_var = tk.StringVar(value="Social Media")
        type_combo = ttk.Combobox(
            type_frame,
            textvariable=type_var,
            values=["Social Media", "Phone", "Email", "Noise", "People", "Hunger/Thirst", "Other"],
            state="readonly",
        )
        type_combo.pack(side=tk.LEFT, padx=10)

        tk.Label(
            distraction_window,
            text="Description:",
            bg="#2c3e50",
            fg="white",
            font=("Arial", 10),
        ).pack(pady=(20, 5))

        desc_text = scrolledtext.ScrolledText(
            distraction_window,
            height=6,
            width=40,
            bg="#34495e",
            fg="white",
            insertbackground="white",
        )
        desc_text.pack(pady=5, padx=20)

        def submit_log() -> None:
            distraction_type = type_var.get().strip()
            description = desc_text.get("1.0", tk.END).strip()

            if not distraction_type:
                self._show_warning("Warning", "Please select a distraction type.")
                return

            self.log_distraction(distraction_type, description)
            self._show_info("Success", "Distraction logged successfully!")
            distraction_window.destroy()

        tk.Button(
            distraction_window,
            text="Log Distraction",
            command=submit_log,
            bg="#e74c3c",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            height=2,
        ).pack(pady=20)

    def show_settings(self) -> None:
        if not self.root:
            return

        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("500x600")
        settings_window.configure(bg="#2c3e50")
        settings_window.resizable(False, False)

        tk.Label(
            settings_window,
            text="Pomodoro Settings",
            bg="#2c3e50",
            fg="white",
            font=("Arial", 16, "bold"),
        ).pack(pady=20)

        timer_frame = tk.Frame(settings_window, bg="#34495e", relief=tk.RAISED, bd=2)
        timer_frame.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(
            timer_frame,
            text="Timer Durations (minutes):",
            bg="#34495e",
            fg="white",
            font=("Arial", 12, "bold"),
        ).pack(pady=10)

        def build_spin(parent, label_text, initial, min_v, max_v):
            row = tk.Frame(parent, bg="#34495e")
            row.pack(pady=5, fill=tk.X, padx=20)
            tk.Label(row, text=label_text, bg="#34495e", fg="white").pack(side=tk.LEFT)
            var = tk.IntVar(value=initial)
            spin = tk.Spinbox(
                row,
                from_=min_v,
                to=max_v,
                width=5,
                textvariable=var,
                bg="#2c3e50",
                fg="white",
                insertbackground="white",
            )
            spin.pack(side=tk.RIGHT)
            return var

        work_var = build_spin(timer_frame, "Work:", self.work_duration // 60, 5, 60)
        short_var = build_spin(timer_frame, "Short Break:", self.short_break // 60, 1, 15)
        long_var = build_spin(timer_frame, "Long Break:", self.long_break // 60, 5, 30)

        goals_frame = tk.Frame(settings_window, bg="#34495e", relief=tk.RAISED, bd=2)
        goals_frame.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(
            goals_frame,
            text="Goals:",
            bg="#34495e",
            fg="white",
            font=("Arial", 12, "bold"),
        ).pack(pady=10)

        daily_var = build_spin(goals_frame, "Sessions per day:", self.daily_goal, 1, 20)
        weekly_var = build_spin(goals_frame, "Sessions per week:", self.weekly_goal, 5, 100)

        appearance_frame = tk.Frame(settings_window, bg="#34495e", relief=tk.RAISED, bd=2)
        appearance_frame.pack(pady=10, padx=20, fill=tk.X)

        tk.Label(
            appearance_frame,
            text="Appearance:",
            bg="#34495e",
            fg="white",
            font=("Arial", 12, "bold"),
        ).pack(pady=10)

        theme_frame = tk.Frame(appearance_frame, bg="#34495e")
        theme_frame.pack(pady=5, fill=tk.X, padx=20)
        tk.Label(theme_frame, text="Theme:", bg="#34495e", fg="white").pack(side=tk.LEFT)

        theme_var = tk.StringVar(value=self.current_theme)
        tk.Radiobutton(
            theme_frame,
            text="Dark",
            variable=theme_var,
            value="dark",
            bg="#34495e",
            fg="white",
            selectcolor="#2c3e50",
        ).pack(side=tk.LEFT, padx=10)
        tk.Radiobutton(
            theme_frame,
            text="Light",
            variable=theme_var,
            value="light",
            bg="#34495e",
            fg="white",
            selectcolor="#2c3e50",
        ).pack(side=tk.LEFT, padx=10)

        sound_frame = tk.Frame(appearance_frame, bg="#34495e")
        sound_frame.pack(pady=5, fill=tk.X, padx=20)
        tk.Label(sound_frame, text="Notification Sound:", bg="#34495e", fg="white").pack(side=tk.LEFT)

        sound_var = tk.StringVar(value=self.current_sound)
        sound_combo = ttk.Combobox(
            sound_frame,
            textvariable=sound_var,
            values=list(self.sound_options.keys()),
            state="readonly",
        )
        sound_combo.pack(side=tk.RIGHT)

        def save_settings_from_ui() -> None:
            self.work_duration = work_var.get() * 60
            self.short_break = short_var.get() * 60
            self.long_break = long_var.get() * 60
            self.daily_goal = daily_var.get()
            self.weekly_goal = weekly_var.get()
            self.current_theme = theme_var.get()
            self.current_sound = sound_var.get()

            self.save_settings()
            self.apply_theme()

            if self.current_session_type and not self.is_running:
                default_time = self._get_default_duration_for_session(self.current_session_type)
                self.remaining_time = default_time
                self._safe_widget_config(self.timer_label, text=self.format_time(default_time))

            self._show_info("Success", "Settings saved successfully!")
            settings_window.destroy()

        tk.Button(
            settings_window,
            text="Save Settings",
            command=save_settings_from_ui,
            bg="#27ae60",
            fg="white",
            font=("Arial", 12, "bold"),
            width=20,
            height=2,
        ).pack(pady=20)

    def apply_theme(self) -> None:
        if not self.root:
            return

        bg = "#2c3e50" if self.current_theme == "dark" else "#ecf0f1"
        fg = "white" if self.current_theme == "dark" else "#2c3e50"

        try:
            self.root.configure(bg=bg)
            self._safe_widget_config(self.session_label, bg=bg, fg=fg)
            self._safe_widget_config(self.quote_label, bg=bg, fg=fg)
        except Exception:
            pass

    def _get_default_duration_for_session(self, session_type: str) -> int:
        if session_type == "work":
            return self.work_duration
        if session_type == "long_break":
            return self.long_break
        return self.short_break

    def update_timer_display(self) -> None:
        if not self.root:
            return

        if self.is_running and self.remaining_time > 0:
            self.remaining_time -= 1
            self._safe_widget_config(self.timer_label, text=self.format_time(self.remaining_time))

            total_time = self._get_default_duration_for_session(self.current_session_type or "work")
            progress = 0 if total_time == 0 else (total_time - self.remaining_time) / total_time

            try:
                if self.progress_bar is not None:
                    self.progress_bar["value"] = progress * 100
            except Exception:
                pass

            self.root.after(1000, self.update_timer_display)
        elif self.is_running and self.remaining_time <= 0:
            self.complete_session()

    def start_session(self, session_type: str) -> None:
        if self.is_running:
            return

        self.is_running = True
        self.current_session_type = session_type
        self.remaining_time = self._get_default_duration_for_session(session_type)

        if session_type == "work":
            self.session_count += 1
            session_name = f"Work Session #{self.session_count}"
            self.send_notification(
                "Work Session Started",
                f"Focus for {self.work_duration // 60} minutes! 🎯",
            )
        elif session_type == "long_break":
            session_name = "Long Break"
            self.send_notification(
                "Long Break Started",
                f"Take a {self.long_break // 60} minute break! ☕",
            )
        else:
            session_name = "Short Break"
            self.send_notification(
                "Short Break Started",
                f"Take a {self.short_break // 60} minute break! 🚶",
            )

        self.start_time = datetime.now()

        self._safe_widget_config(self.session_label, text=session_name)
        self._safe_widget_config(self.timer_label, text=self.format_time(self.remaining_time))

        if self.start_btn:
            self.start_btn.config(state=tk.DISABLED)
        if self.pause_btn:
            self.pause_btn.config(state=tk.NORMAL)
        if self.stop_btn:
            self.stop_btn.config(state=tk.NORMAL)
        if self.resume_btn:
            self.resume_btn.config(state=tk.DISABLED)

        if self.root:
            self.update_timer_display()

    def pause_session(self) -> None:
        self.is_running = False
        if self.pause_btn:
            self.pause_btn.config(state=tk.DISABLED)
        if self.resume_btn:
            self.resume_btn.config(state=tk.NORMAL)

    def resume_session(self) -> None:
        if self.remaining_time <= 0 or not self.current_session_type:
            return
        self.is_running = True
        if self.pause_btn:
            self.pause_btn.config(state=tk.NORMAL)
        if self.resume_btn:
            self.resume_btn.config(state=tk.DISABLED)
        if self.root:
            self.update_timer_display()

    def stop_session(self) -> None:
        self.is_running = False
        self.remaining_time = self.work_duration
        self.current_session_type = None

        if self.start_btn:
            self.start_btn.config(state=tk.NORMAL)
        if self.pause_btn:
            self.pause_btn.config(state=tk.DISABLED)
        if self.resume_btn:
            self.resume_btn.config(state=tk.DISABLED)
        if self.stop_btn:
            self.stop_btn.config(state=tk.DISABLED)

        self._safe_widget_config(self.timer_label, text=self.format_time(self.work_duration))
        self._safe_widget_config(self.session_label, text="Ready to Start")

        try:
            if self.progress_bar is not None:
                self.progress_bar["value"] = 0
        except Exception:
            pass

    def complete_session(self) -> None:
        self.is_running = False
        if not self.current_session_type:
            return

        duration = self._get_default_duration_for_session(self.current_session_type)

        if self.current_session_type == "work":
            self.play_sound("complete")
            self.send_notification(
                "Work Session Completed!",
                "Time for a break! 🎉",
                timeout=10,
                play_sound_too=False,
            )

            feedback = self.ask_productivity()
            distractions_count = sum(1 for d in self.distractions if d.get("session_count") == self.session_count)

            self.log_session(
                session_type="work",
                duration=duration,
                productivity_rating=feedback.get("rating"),
                notes=feedback.get("notes", ""),
                distractions_count=distractions_count,
            )

            motivational_msg = self.get_motivational_message(feedback.get("rating"))

            if self.root:
                self._show_info(
                    "Session Complete!",
                    f"Great job! Session #{self.session_count} completed!\n\n{motivational_msg}",
                )

                next_session = "long_break" if self.session_count % 4 == 0 else "short_break"
                self.start_session(next_session)
            else:
                print(f"Session #{self.session_count} completed. {motivational_msg}")
                self.stop_session()
        else:
            self.send_notification(
                "Break Finished",
                "Ready for next work session? 💪",
                timeout=5,
            )
            self.stop_session()

    def create_gui(self) -> None:
        self.root = tk.Tk()
        self.root.title("Enhanced Pomodoro Timer")
        self.root.geometry("800x600")
        self.root.configure(bg="#2c3e50")

        header_frame = tk.Frame(self.root, bg="#34495e", relief=tk.RAISED, bd=2)
        header_frame.pack(pady=20, padx=20, fill=tk.X)

        tk.Label(
            header_frame,
            text="🍅 Enhanced Pomodoro Timer",
            bg="#34495e",
            fg="white",
            font=("Arial", 20, "bold"),
        ).pack(pady=15)

        timer_frame = tk.Frame(self.root, bg="#2c3e50")
        timer_frame.pack(pady=20)

        self.session_label = tk.Label(
            timer_frame,
            text="Ready to Start",
            bg="#2c3e50",
            fg="white",
            font=("Arial", 16, "bold"),
        )
        self.session_label.pack()

        self.timer_label = tk.Label(
            timer_frame,
            text=self.format_time(self.work_duration),
            bg="#2c3e50",
            fg="#e74c3c",
            font=("Arial", 48, "bold"),
        )
        self.timer_label.pack(pady=10)

        self.progress_bar = ttk.Progressbar(timer_frame, orient=tk.HORIZONTAL, length=300, mode="determinate")
        self.progress_bar.pack(pady=10)

        control_frame = tk.Frame(self.root, bg="#2c3e50")
        control_frame.pack(pady=20)

        self.start_btn = tk.Button(
            control_frame,
            text="Start Work Session",
            command=lambda: self.start_session("work"),
            bg="#27ae60",
            fg="white",
            font=("Arial", 12, "bold"),
            width=15,
            height=2,
        )
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.pause_btn = tk.Button(
            control_frame,
            text="Pause",
            command=self.pause_session,
            bg="#f39c12",
            fg="white",
            font=("Arial", 12, "bold"),
            width=10,
            height=2,
            state=tk.DISABLED,
        )
        self.pause_btn.pack(side=tk.LEFT, padx=5)

        self.resume_btn = tk.Button(
            control_frame,
            text="Resume",
            command=self.resume_session,
            bg="#3498db",
            fg="white",
            font=("Arial", 12, "bold"),
            width=10,
            height=2,
            state=tk.DISABLED,
        )
        self.resume_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = tk.Button(
            control_frame,
            text="Stop",
            command=self.stop_session,
            bg="#e74c3c",
            fg="white",
            font=("Arial", 12, "bold"),
            width=10,
            height=2,
            state=tk.DISABLED,
        )
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        quick_frame = tk.Frame(self.root, bg="#2c3e50")
        quick_frame.pack(pady=10)

        tk.Button(
            quick_frame,
            text="Short Break",
            command=lambda: self.start_session("short_break"),
            bg="#3498db",
            fg="white",
            font=("Arial", 10, "bold"),
            width=12,
            height=1,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            quick_frame,
            text="Long Break",
            command=lambda: self.start_session("long_break"),
            bg="#9b59b6",
            fg="white",
            font=("Arial", 10, "bold"),
            width=12,
            height=1,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            quick_frame,
            text="Log Distraction",
            command=self.show_distraction_log,
            bg="#e67e22",
            fg="white",
            font=("Arial", 10, "bold"),
            width=12,
            height=1,
        ).pack(side=tk.LEFT, padx=5)

        menu_frame = tk.Frame(self.root, bg="#2c3e50")
        menu_frame.pack(pady=20)

        tk.Button(
            menu_frame,
            text="📊 Daily Analysis",
            command=lambda: self.generate_analysis("daily"),
            bg="#16a085",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            height=2,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            menu_frame,
            text="📈 Weekly Analysis",
            command=lambda: self.generate_analysis("weekly"),
            bg="#2980b9",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            height=2,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            menu_frame,
            text="📅 Monthly Analysis",
            command=lambda: self.generate_analysis("monthly"),
            bg="#8e44ad",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            height=2,
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            menu_frame,
            text="⚙️ Settings",
            command=self.show_settings,
            bg="#7f8c8d",
            fg="white",
            font=("Arial", 10, "bold"),
            width=15,
            height=2,
        ).pack(side=tk.LEFT, padx=5)

        stats_frame = tk.Frame(self.root, bg="#34495e", relief=tk.RAISED, bd=2)
        stats_frame.pack(pady=10, padx=20, fill=tk.X)

        self.stats_label = tk.Label(
            stats_frame,
            text=f"Today: 0/{self.daily_goal} sessions | Week: 0/{self.weekly_goal} sessions",
            bg="#34495e",
            fg="white",
            font=("Arial", 11),
        )
        self.stats_label.pack(pady=10)

        quote_frame = tk.Frame(self.root, bg="#2c3e50")
        quote_frame.pack(pady=10, fill=tk.X, padx=20)

        self.quote_label = tk.Label(
            quote_frame,
            text="Ready to boost your productivity! 🚀",
            bg="#2c3e50",
            fg="#bdc3c7",
            font=("Arial", 10, "italic"),
            wraplength=600,
        )
        self.quote_label.pack()

        self.apply_theme()
        self.update_stats_display()

    def update_stats_display(self) -> None:
        try:
            df_today = self.get_progress_data("daily")
            today_sessions = len(df_today[df_today["session_type"] == "work"])

            df_week = self.get_progress_data("weekly")
            week_sessions = len(df_week[df_week["session_type"] == "work"])

            stats_text = f"Today: {today_sessions}/{self.daily_goal} sessions | Week: {week_sessions}/{self.weekly_goal} sessions"
            self._safe_widget_config(self.stats_label, text=stats_text)

            if self.quote_label is not None:
                self.quote_label.config(text=random.choice(self.motivational_quotes))

            if self.root:
                self.root.after(30000, self.update_stats_display)
        except Exception as e:
            print(f"Error updating stats: {e}")
            if self.root:
                self.root.after(30000, self.update_stats_display)

    def run(self) -> None:
        try:
            self.create_gui()
            self.root.mainloop()
        except Exception as e:
            print(f"Application error: {e}")
            raise
        finally:
            self.save_settings()
            self.save_distractions()


def check_dependencies() -> bool:
    missing = []

    try:
        import matplotlib  # noqa: F401
    except Exception:
        missing.append("matplotlib")

    try:
        import pandas  # noqa: F401
    except Exception:
        missing.append("pandas")

    try:
        import tkinter  # noqa: F401
    except Exception:
        missing.append("tkinter")
    except ImportError:
        missing.append("tkinter")

    if missing:
        print("Missing dependencies:", ", ".join(missing))
        print("Install them with:")
        print("pip install matplotlib pandas plyer")
        return False

    return True


def main() -> None:
    print("🚀 Starting Enhanced Pomodoro Timer...")
    print("Features: Session tracking, Productivity analysis, Charts, Notifications, Goals, Distraction logging")

    if check_dependencies():
        app = EnhancedPomodoro()
        app.run()


if __name__ == "__main__":
    main()
