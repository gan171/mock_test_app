# In file: migrate_to_db.py

import os
import json
import sqlite3
import logging
from datetime import date
from services.question_store import QuestionStore
from utils.helpers import resource_path

# Setup basic logging for the script
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


def migrate_json_to_sqlite():
    """
    Finds all .json files in the 'saved_questions' directory, reads them,
    and saves them to the new SQLite database using an absolute path.
    """
    print("--- Starting Database Migration ---")

    # This will connect to or create the data/study_hub.db file and the tables
    db_store = QuestionStore()

    # Use the resource_path helper to correctly locate the 'saved_questions' folder
    question_root_folder = resource_path("saved_questions")

    print(f"Scanning for .json files in source folder: '{question_root_folder}'")

    if not os.path.exists(question_root_folder):
        print(f"\nERROR: The source folder '{question_root_folder}' was not found.")
        print("       Please make sure your 'saved_questions' folder is in the same main folder as your main.py file.")
        return

    total_files = 0
    migrated_count = 0
    error_count = 0

    # Walk through the specified folder to find all .json files
    for root, _, files in os.walk(question_root_folder):
        for filename in files:
            if filename.endswith(".json"):
                total_files += 1
                filepath = os.path.join(root, filename)

                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        q_data = json.load(f)

                    # Validate that the JSON file has the essential 'question' key
                    if "question" not in q_data or not q_data["question"]:
                        print(f"  -> WARNING: 'question' text is missing or empty in file {filename}. Skipping.")
                        error_count += 1
                        continue

                    # The 'filename' key is used as the unique ID in the database
                    q_data['filename'] = filename

                    success, _ = db_store.save_question(q_data)

                    if success:
                        migrated_count += 1
                    else:
                        print(f"  -> FAILED to save {filename} to database. Check app_errors.log for details.")
                        error_count += 1

                except json.JSONDecodeError:
                    print(f"  -> ERROR: Could not read invalid JSON from file {filename}. Skipping.")
                    error_count += 1
                except Exception as e:
                    print(f"  -> UNEXPECTED ERROR processing file {filename}: {e}")
                    error_count += 1

    print("\n--- Migration Complete ---")
    print(f"Total JSON files found: {total_files}")
    print(f"Successfully migrated:   {migrated_count}")
    print(f"Errors/Failures:        {error_count}")


def verify_data_in_db():
    """Connects to the DB and prints a few records to verify what was saved."""
    print("\n--- Verifying Data in Database ---")
    try:
        conn = sqlite3.connect(resource_path("data/study_hub.db"))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Get total count
        cursor.execute("SELECT COUNT(*) FROM questions")
        count = cursor.fetchone()[0]
        print(f"Total rows in database: {count}")

        # Fetch and print one sample record
        cursor.execute("SELECT * FROM questions ORDER BY RANDOM() LIMIT 1")
        row = cursor.fetchone()

        if row:
            print("\n--- Sample Record Verification ---")
            print("A random question from the database:")
            for key in row.keys():
                # Print shorter content for brevity
                value = str(row[key])
                if len(value) > 70:
                    value = value[:67] + "..."
                print(f"  -> {key}: {value}")
        else:
            print("No data was found in the database to verify.")
        conn.close()
    except Exception as e:
        print(f"ERROR: Could not verify data in DB. {e}")


if __name__ == "__main__":
    migrate_json_to_sqlite()
    verify_data_in_db()