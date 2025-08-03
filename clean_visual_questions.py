# In file: master_cleanup.py

import sqlite3
import os
from utils.helpers import resource_path


def smart_cleanup_visual_questions():
    """
    A comprehensive script that safely deletes visual questions from the
    database AND removes their corresponding entries from the processed files log.
    """
    print("--- Starting Master Cleanup Script for Visual Questions ---")
    db_path = resource_path("data/study_hub.db")
    log_file_path = resource_path("data/processed_files.log")

    if not os.path.exists(db_path):
        print(f"ERROR: Database file not found at '{db_path}'. Cannot run cleanup.")
        return

    conn = None
    try:
        # --- Step 1: Find all visual questions to be deleted ---
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT original_filename FROM questions WHERE options_are_visual = 1")
        rows_to_delete = cursor.fetchall()

        # Create a set of filenames for fast lookup
        filenames_to_remove = {row['original_filename'] for row in rows_to_delete}

        if not filenames_to_remove:
            print("No visual questions found in the database. Cleanup is not needed.")
            return

        print(f"Found {len(filenames_to_remove)} visual questions to remove from the database and log file.")

        # --- Step 2: Delete the questions from the database ---
        cursor.execute("DELETE FROM questions WHERE options_are_visual = 1")
        deleted_db_count = cursor.rowcount
        conn.commit()
        print(f"Successfully deleted {deleted_db_count} records from the database.")

        # --- Step 3: Clean the processed_files.log ---
        if not os.path.exists(log_file_path):
            print("Log file not found. No log cleaning needed.")
        else:
            with open(log_file_path, 'r') as f:
                all_log_lines = f.readlines()

            # Create a new list, keeping only the lines that are NOT in our removal set
            cleaned_log_lines = [line for line in all_log_lines if line.strip() not in filenames_to_remove]

            # Rewrite the log file with the cleaned list
            with open(log_file_path, 'w') as f:
                f.writelines(cleaned_log_lines)

            removed_log_count = len(all_log_lines) - len(cleaned_log_lines)
            print(f"Successfully removed {removed_log_count} entries from the processed files log.")

    except sqlite3.Error as e:
        print(f"An error occurred during the database operation: {e}")
    finally:
        if conn:
            conn.close()

    print("\n--- Master Cleanup Complete ---")


if __name__ == "__main__":
    smart_cleanup_visual_questions()