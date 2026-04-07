import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "src"))

from enhanced_pomodoro import EnhancedPomodoro


class TestEnhancedPomodoro:
    @pytest.fixture
    def pomodoro(self, tmp_path: Path):
        db_file = tmp_path / "test_pomodoro.db"
        settings_file = tmp_path / "test_settings.json"
        distractions_file = tmp_path / "test_distractions.json"

        pomo = EnhancedPomodoro(
            db_file=db_file,
            settings_file=settings_file,
            distractions_file=distractions_file,
            enable_notifications=False,
        )
        return pomo

    def test_initialization(self, pomodoro):
        assert pomodoro.work_duration == 1500
        assert pomodoro.short_break == 300
        assert pomodoro.long_break == 900
        assert pomodoro.daily_goal == 8
        assert pomodoro.weekly_goal == 40
        assert pomodoro.is_running is False
        assert pomodoro.session_count == 0

    def test_format_time(self, pomodoro):
        assert pomodoro.format_time(1500) == "25:00"
        assert pomodoro.format_time(300) == "05:00"
        assert pomodoro.format_time(65) == "01:05"
        assert pomodoro.format_time(0) == "00:00"

    def test_database_setup(self, pomodoro):
        conn = sqlite3.connect(pomodoro.db_file)
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {table[0] for table in cursor.fetchall()}

        assert "sessions" in tables
        assert "goals" in tables
        assert "team_sessions" in tables

        conn.close()

    def test_session_logging(self, pomodoro):
        pomodoro.log_session(
            session_type="work",
            duration=1500,
            productivity_rating=4,
            notes="Test session",
            distractions_count=2,
        )

        conn = sqlite3.connect(pomodoro.db_file)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE session_type = 'work'")
        sessions = cursor.fetchall()

        assert len(sessions) == 1
        session = sessions[0]
        assert session[3] == "work"
        assert session[4] == 1500
        assert session[5] == 4
        assert session[6] == "Test session"
        assert session[7] == 2

        conn.close()

    def test_settings_management(self, pomodoro):
        pomodoro.work_duration = 1800
        pomodoro.daily_goal = 10
        pomodoro.current_theme = "light"
        pomodoro.current_sound = "none"

        pomodoro.save_settings()

        new_pomo = EnhancedPomodoro(
            db_file=pomodoro.db_file,
            settings_file=pomodoro.settings_file,
            distractions_file=pomodoro.distractions_file,
            enable_notifications=False,
        )

        assert new_pomo.work_duration == 1800
        assert new_pomo.daily_goal == 10
        assert new_pomo.current_theme == "light"
        assert new_pomo.current_sound == "none"

    def test_distraction_logging(self, pomodoro):
        pomodoro.log_distraction("Social Media", "Checked Twitter during work")

        assert len(pomodoro.distractions) == 1
        distraction = pomodoro.distractions[0]
        assert distraction["type"] == "Social Media"
        assert distraction["description"] == "Checked Twitter during work"

        new_pomo = EnhancedPomodoro(
            db_file=pomodoro.db_file,
            settings_file=pomodoro.settings_file,
            distractions_file=pomodoro.distractions_file,
            enable_notifications=False,
        )

        assert len(new_pomo.distractions) == 1
        assert new_pomo.distractions[0]["type"] == "Social Media"

    def test_motivational_messages(self, pomodoro):
        high_msg = pomodoro.get_motivational_message(5)
        assert high_msg in pomodoro.motivational_quotes

        low_msg = pomodoro.get_motivational_message(2)
        assert any(advice in low_msg for advice in pomodoro.advice_low_productivity)

        default_msg = pomodoro.get_motivational_message()
        assert default_msg in pomodoro.motivational_quotes

    def test_progress_data_retrieval(self, pomodoro):
        conn = sqlite3.connect(pomodoro.db_file)
        cursor = conn.cursor()

        test_time = datetime.now() - timedelta(hours=1)
        cursor.execute(
            """
            INSERT INTO sessions (start_time, end_time, session_type, duration, productivity_rating)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                test_time.isoformat(sep=" "),
                datetime.now().isoformat(sep=" "),
                "work",
                1500,
                4,
            ),
        )

        conn.commit()
        conn.close()

        df = pomodoro.get_progress_data("daily")
        assert len(df) >= 1
        assert "work" in df["session_type"].values

    def test_start_pause_resume_stop_without_gui(self, pomodoro):
        pomodoro.start_session("work")
        assert pomodoro.is_running is True
        assert pomodoro.current_session_type == "work"
        assert pomodoro.remaining_time == 1500

        pomodoro.pause_session()
        assert pomodoro.is_running is False

        pomodoro.resume_session()
        assert pomodoro.is_running is True

        pomodoro.stop_session()
        assert pomodoro.is_running is False
        assert pomodoro.current_session_type is None
        assert pomodoro.remaining_time == pomodoro.work_duration


if __name__ == "__main__":
    pytest.main([__file__])
