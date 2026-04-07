import os
import sqlite3
import tempfile


class TestDatabase:
    def test_database_operations(self):
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
            conn = None
            try:
                conn = sqlite3.connect(tmp.name)
                cursor = conn.cursor()

                cursor.execute(
                    """
                    CREATE TABLE test_sessions (
                        id INTEGER PRIMARY KEY,
                        name TEXT,
                        value INTEGER
                    )
                    """
                )

                cursor.execute(
                    """
                    INSERT INTO test_sessions (name, value)
                    VALUES (?, ?)
                    """,
                    ("test", 123),
                )

                conn.commit()

                cursor.execute("SELECT * FROM test_sessions")
                result = cursor.fetchone()

                assert result[1] == "test"
                assert result[2] == 123

            finally:
                if conn is not None:
                    conn.close()
                os.unlink(tmp.name)
