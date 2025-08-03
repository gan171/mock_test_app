# In file: clean_explanations.py

import sqlite3
import os
from utils.helpers import resource_path


def clean_bad_explanations():
    """
    Finds all questions with a saved error message in the explanation field
    and resets them to allow for re-fetching.
    """
    print("--- Starting Explanation Cleanup Script ---")
    db_path = resource_path("data/study_hub.db")

    if not os.path.exists(db_path):
        print(f"ERROR: Database file not found at '{db_path}'. Cannot run cleanup.")
        return

    # The specific error message pattern we are looking for
    error_string_pattern = "%Could not generate explanation%"

    updated_count = 0
    conn = None  # Initialize conn to None

    try:
        # Connect to the database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Find all rows with the bad explanation
        cursor.execute("SELECT id, question_text FROM questions WHERE explanation LIKE ?", (error_string_pattern,))
        rows_to_fix = cursor.fetchall()

        if not rows_to_fix:
            print("No corrupted explanations found. Your database is clean!")
            return

        print(f"Found {len(rows_to_fix)} questions with saved error messages. Fixing now...")

        # Loop through them and reset the explanation field to NULL (empty)
        for row in rows_to_fix:
            question_id = row[0]
            question_text_snippet = (row[1] or "")[:50] + "..."  # Safely handle None

            cursor.execute("UPDATE questions SET explanation = NULL WHERE id = ?", (question_id,))
            print(f"  -> Reset explanation for question ID {question_id} ('{question_text_snippet}')")
            updated_count += 1

        # Commit all the changes to the database at once
        conn.commit()
        print("\n--- Cleanup Complete ---")
        print(f"Successfully reset {updated_count} question explanations.")

    except sqlite3.Error as e:
        print(f"An error occurred during database operation: {e}")
    finally:
        if conn:
            conn.close()


if __name__ == "__main__":
    clean_bad_explanations()