# In file: clean_duplicates.py

import sqlite3
import os
from collections import defaultdict
from utils.helpers import resource_path


def cleanup_duplicate_questions():
    """
    Finds and automatically deletes duplicate questions from the database,
    keeping the first-added version and cleaning the processed_files.log.
    """
    print("--- Starting Duplicate Cleanup Script ---")
    db_path = resource_path("data/study_hub.db")
    log_file_path = resource_path("data/processed_files.log")

    if not os.path.exists(db_path):
        print(f"ERROR: Database file not found. Cannot run cleanup.")
        return

    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT id, question_text, original_filename FROM questions")
        all_questions = cursor.fetchall()

        questions_by_text = defaultdict(list)
        for q in all_questions:
            questions_by_text[q['question_text'].strip()].append(q)

        duplicate_groups = {text: group for text, group in questions_by_text.items() if len(group) > 1}

        if not duplicate_groups:
            print("No duplicate questions found. Your database is clean!")
            return

        print(f"Found {len(duplicate_groups)} groups of duplicates to clean.\n")

        total_deleted_count = 0
        filenames_to_remove_from_log = set()

        for text, group in duplicate_groups.items():
            # Sort the group by ID to find the one that was added first
            group.sort(key=lambda x: x['id'])
            question_to_keep = group[0]
            questions_to_delete = group[1:]

            print(f"Cleaning duplicates for: '{text[:60]}...'")
            print(f"  -> Keeping original with ID: {question_to_keep['id']}")

            for q_to_delete in questions_to_delete:
                cursor.execute("DELETE FROM questions WHERE id = ?", (q_to_delete['id'],))
                print(f"  -> Deleting duplicate with ID: {q_to_delete['id']}")
                filenames_to_remove_from_log.add(q_to_delete['original_filename'])
                total_deleted_count += 1

        conn.commit()
        print(f"\nSuccessfully deleted {total_deleted_count} duplicate records from the database.")

        # Clean the log file
        if os.path.exists(log_file_path):
            with open(log_file_path, 'r') as f:
                all_log_lines = f.readlines()

            cleaned_log_lines = [line for line in all_log_lines if line.strip() not in filenames_to_remove_from_log]

            with open(log_file_path, 'w') as f:
                f.writelines(cleaned_log_lines)

            print(f"Removed {len(filenames_to_remove_from_log)} corresponding entries from the processed files log.")

    except sqlite3.Error as e:
        print(f"An error occurred during the database operation: {e}")
    finally:
        if conn:
            conn.close()

    print("\n--- Cleanup Complete ---")


if __name__ == "__main__":
    cleanup_duplicate_questions()