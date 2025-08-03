# In file: services/question_store.py
# This is the new debug-ready version.

import sqlite3
import json
import os
import logging

# In file: services/question_store.py

import sqlite3
import json
import os
import logging
import random
from datetime import date

from utils.helpers import resource_path


class QuestionStore:
    def __init__(self, db_path="data/study_hub.db"):
        os.makedirs("data", exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self._create_tables()

        # In file: services/question_store.py
        # Inside the QuestionStore class

    def _create_tables(self):
        """Creates or updates the necessary database tables."""
        try:
            self.cursor.execute("""
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_text TEXT, question_image_path TEXT, options TEXT,
                    options_are_visual INTEGER DEFAULT 0, correct_answer_index INTEGER,
                    explanation TEXT, personal_note TEXT, topic TEXT, sub_topic TEXT,
                    mastered_status TEXT DEFAULT 'New', learning_data TEXT,
                    performance_history TEXT, original_filename TEXT UNIQUE,
                    is_bookmarked INTEGER DEFAULT 0
                )
            """)

            # --- THIS IS THE NEW PART ---
            # Add the 'source_image_path' column if it doesn't already exist
            self.cursor.execute("ALTER TABLE questions ADD COLUMN source_image_path TEXT")
            print("Database check: 'source_image_path' column added or already exists.")

            self.conn.commit()
        except sqlite3.OperationalError as e:
            # This error occurs if the column already exists, which is fine.
            if "duplicate column name" in str(e):
                pass
            else:
                logging.error(f"DATABASE ERROR: Could not create/update tables: {e}")

    def save_question(self, q_data):
        try:
            original_filename = q_data.get("filename") or q_data.get("original_filename")
            if not original_filename:
                original_filename = f"manual_{date.today().isoformat()}_{random.randint(1000, 9999)}"

            self.cursor.execute("SELECT id FROM questions WHERE original_filename = ?", (original_filename,))
            result = self.cursor.fetchone()

            update_tuple = (
                q_data.get("question_text") or q_data.get("question", ""),  # Check for both old and new keys
                q_data.get("question_image_path"),
                json.dumps(q_data.get("options", [])),
                1 if q_data.get("options_are_visual") else 0,
                q_data.get("correct_answer_index"),
                q_data.get("explanation"), q_data.get("personal_note"),
                q_data.get("topic"), q_data.get("sub_topic"),
                q_data.get("mastered_status", "New"),
                json.dumps(q_data.get("learning_data", {})),
                json.dumps(q_data.get("performance_history", [])),
            )

            if result:
                q_id = result[0]
                self.cursor.execute(f"""UPDATE questions SET 
                    question_text=?, question_image_path=?, options=?, options_are_visual=?,
                    correct_answer_index=?, explanation=?, personal_note=?, topic=?, sub_topic=?,
                    mastered_status=?, learning_data=?, performance_history=? 
                    WHERE id=?""", (*update_tuple, q_id))
            else:
                self.cursor.execute(f"""INSERT INTO questions (
                    question_text, question_image_path, options, options_are_visual,
                    correct_answer_index, explanation, personal_note, topic, sub_topic,
                    mastered_status, learning_data, performance_history, original_filename
                    ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", (*update_tuple, original_filename))

            self.conn.commit()
            return True, original_filename
        except sqlite3.Error as e:
            logging.error(f"DATABASE ERROR in save_question for '{original_filename}': {e}")
            return False, original_filename

        # In file: services/question_store.py
        # Inside the QuestionStore class

    def get_all_questions(self, topic_filter=None, bookmarked_only=False):
        """Fetches all questions, with optional filters for topic and bookmarks."""
        try:
            query = "SELECT * FROM questions"
            conditions = []
            params = []

            if topic_filter:
                conditions.append("topic = ?")
                params.append(topic_filter)

            # --- NEW: Add bookmark filter to the query ---
            if bookmarked_only:
                conditions.append("is_bookmarked = 1")

            if conditions:
                query += " WHERE " + " AND ".join(conditions)

            self.cursor.execute(query, params)
            rows = self.cursor.fetchall()

            questions = []
            for row in rows:
                q_dict = dict(row)
                q_dict['options'] = json.loads(q_dict.get('options', '[]') or '[]')
                q_dict['learning_data'] = json.loads(q_dict.get('learning_data', '{}') or '{}')
                q_dict['performance_history'] = json.loads(q_dict.get('performance_history', '[]') or '[]')
                q_dict['filename'] = q_dict.get('original_filename')
                questions.append(q_dict)
            return questions
        except sqlite3.Error as e:
            logging.error(f"DATABASE ERROR in get_all_questions: {e}")
            return []

        # In file: services/question_store.py
        # Inside the QuestionStore class

    def delete_question(self, filename):
        """
        Deletes a question from the database AND removes its corresponding
        entry from the processed_files.log to allow for re-importing.
        """
        try:
            # --- Step 1: Delete from the database ---
            self.cursor.execute("DELETE FROM questions WHERE original_filename = ?", (filename,))
            db_deleted = self.cursor.rowcount > 0
            self.conn.commit()

            if not db_deleted:
                # If nothing was deleted from the DB, no need to touch the log file
                print(f"DEBUG: No question with filename '{filename}' found in database to delete.")
                return False

            # --- Step 2: Clean the processed_files.log ---
            log_file_path = resource_path("data/processed_files.log")
            if os.path.exists(log_file_path):
                # Read all lines from the log
                with open(log_file_path, 'r') as f:
                    all_log_lines = f.readlines()

                # Create a new list, keeping only the lines that are NOT the deleted file
                # We use os.path.normpath to handle any potential slash differences (e.g., \ vs /)
                cleaned_log_lines = [
                    line for line in all_log_lines
                    if os.path.normpath(line.strip()) != os.path.normpath(filename)
                ]

                # Rewrite the log file with the cleaned list
                with open(log_file_path, 'w') as f:
                    f.writelines(cleaned_log_lines)

                print(f"DEBUG: Removed '{filename}' from processed_files.log")

            return True  # Return True indicating success

        except sqlite3.Error as e:
            logging.error(f"DATABASE ERROR in delete_question: {e}")
            return False
        except IOError as e:
            logging.error(f"FILE I/O ERROR in delete_question while cleaning log: {e}")
            # The DB deletion succeeded, but log cleaning failed. Still return True.
            return True

        # In file: services/question_store.py
        # Inside the QuestionStore class

        # In file: services/question_store.py
        # Inside the QuestionStore class

    def get_question_by_filename(self, filename):
        """Fetches a single, specific question from the database by its filename."""
        try:
            self.cursor.execute("SELECT * FROM questions WHERE original_filename = ?", (filename,))
            row = self.cursor.fetchone()
            if not row:
                return None

            # Convert the database row to a dictionary
            q_dict = dict(row)
            # Deserialize JSON fields
            q_dict['options'] = json.loads(q_dict.get('options', '[]') or '[]')
            q_dict['learning_data'] = json.loads(q_dict.get('learning_data', '{}') or '{}')
            q_dict['performance_history'] = json.loads(q_dict.get('performance_history', '[]') or '[]')
            q_dict['filename'] = q_dict.get('original_filename')  # for backward compatibility
            return q_dict
        except sqlite3.Error as e:
            logging.error(f"DATABASE ERROR in get_question_by_filename: {e}")
            return None

    def toggle_bookmark_status(self, question_id):
        """Toggles the bookmark status for a given question ID."""
        try:
            # First, get the current status
            self.cursor.execute("SELECT is_bookmarked FROM questions WHERE id = ?", (question_id,))
            result = self.cursor.fetchone()
            if result is None:
                return None

            # Flip the status (0 becomes 1, 1 becomes 0)
            new_status = 1 - result['is_bookmarked']

            # Update the database with the new status
            self.cursor.execute("UPDATE questions SET is_bookmarked = ? WHERE id = ?", (new_status, question_id))
            self.conn.commit()

            print(f"DEBUG: Toggled bookmark for question ID {question_id} to {new_status}")
            return new_status
        except sqlite3.Error as e:
            logging.error(f"DATABASE ERROR in toggle_bookmark_status: {e}")
            return None

    def check_for_duplicate(self, question_text):
        try:
            self.cursor.execute("SELECT original_filename FROM questions WHERE question_text = ?", (question_text,))
            result = self.cursor.fetchone()
            return result['original_filename'] if result else None
        except sqlite3.Error as e:
            logging.error(f"DATABASE ERROR in check_for_duplicate: {e}")
            return None

    def get_session_history(self):
        return []

    def save_session_summary(self, summary):
        print("NOTE: save_session_summary needs to be migrated to the database.")
        pass