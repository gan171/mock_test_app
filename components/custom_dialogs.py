# In file: components/custom_dialogs.py
from datetime import date

import customtkinter as ctk
from tkinter import messagebox
from theme import Theme


# --- Custom Dialogs ---
class BatchModeDialog(ctk.CTkToplevel):
    def __init__(self, parent, file_count):
        super().__init__(parent)
        self.title("Choose Batch Mode")
        self.geometry("400x250")
        self.transient(parent)
        self.grab_set()
        self.result = None
        ctk.CTkLabel(self, text=f"You have selected {file_count} images.", font=ctk.CTkFont(**Theme.BODY_FONT)).pack(
            pady=10)
        ctk.CTkLabel(self, text="Please choose a processing mode:", font=ctk.CTkFont(**Theme.ENTRY_FONT)).pack(pady=5)
        ctk.CTkButton(self, text="Manual Review", command=lambda: self.set_result("manual"), height=40,
                      font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(pady=10, padx=20, fill="x")
        ctk.CTkLabel(self, text="Review each question before saving. Best for accuracy.", text_color="gray").pack()
        ctk.CTkButton(self, text="Fully Automatic", command=lambda: self.set_result("auto"), height=40,
                      font=ctk.CTkFont(**Theme.BUTTON_FONT), fg_color=Theme.SUCCESS_COLOR).pack(pady=10, padx=20,
                                                                                                fill="x")
        ctk.CTkLabel(self, text="Save all new questions automatically. Best for speed.", text_color="gray").pack()

    def set_result(self, mode): self.result = mode; self.destroy()

    def get_choice(self): self.master.wait_window(self); return self.result


# In file: components/custom_dialogs.py

class TestSetupDialog(ctk.CTkToplevel):
    def __init__(self, parent, subject, question_store):
        super().__init__(parent)
        self.title("Setup Study Session")
        self.transient(parent)
        self.grab_set()

        self.result = None
        self.question_store = question_store
        self.subject = subject

        # --- UI Setup ---
        self.geometry("400x380")
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(expand=True, fill="both", padx=20, pady=10)

        ctk.CTkLabel(main_frame, text="Configure Your Study Session", font=ctk.CTkFont(**Theme.H3_FONT)).pack()

        # --- Stats Frame ---
        stats_frame = ctk.CTkFrame(main_frame)
        stats_frame.pack(fill="x", pady=10)
        self.total_label = ctk.CTkLabel(stats_frame, text="Total Questions in Filter: ...",
                                        font=ctk.CTkFont(**Theme.SMALL_FONT))
        self.due_label = ctk.CTkLabel(stats_frame, text="Due for Review: ...", font=ctk.CTkFont(**Theme.SMALL_FONT))
        self.new_label = ctk.CTkLabel(stats_frame, text="New Questions: ...", font=ctk.CTkFont(**Theme.SMALL_FONT))
        self.total_label.pack(anchor="w", padx=10)
        self.due_label.pack(anchor="w", padx=10)
        self.new_label.pack(anchor="w", padx=10)

        # --- Filter Setup ---
        ctk.CTkLabel(main_frame, text="Filter by Topic:").pack(pady=(10, 0))

        all_sub_topics = sorted(list(set(
            (q.get("sub_topic") or "").strip() for q in self.question_store.get_all_questions(topic_filter=subject) if
            (q.get("sub_topic") or "").strip())))
        filter_options = ["-- All Due & New Questions --", "-- BOOKMARKED QUESTIONS --"] + all_sub_topics

        self.filter_menu = ctk.CTkOptionMenu(main_frame, values=filter_options, command=self.update_stats)
        self.filter_menu.pack(padx=20, fill="x")

        # --- Session Size ---
        ctk.CTkLabel(main_frame, text="Number of questions for this session:").pack(pady=(15, 0))
        self.num_total_entry = ctk.CTkEntry(main_frame, placeholder_text="20")
        self.num_total_entry.pack(padx=20, fill="x")

        ctk.CTkButton(main_frame, text="Start Session", command=self.start, height=40).pack(pady=20)

        # --- Initial Stat Calculation ---
        self.update_stats()

    def update_stats(self, filter_choice=None):
        """Called whenever the filter changes to update the stat labels."""
        if filter_choice is None:
            filter_choice = self.filter_menu.get()

        bookmarked_only = (filter_choice == "-- BOOKMARKED QUESTIONS --")

        # Get all questions that match the main topic and bookmark status
        base_questions = self.question_store.get_all_questions(
            topic_filter=self.subject,
            bookmarked_only=bookmarked_only
        )

        # Apply sub-topic filter if one is chosen
        if filter_choice not in ["-- All Due & New Questions --", "-- BOOKMARKED QUESTIONS --"]:
            question_pool = [q for q in base_questions if (q.get("sub_topic") or "") == filter_choice]
        else:
            question_pool = base_questions

        today_str = str(date.today())

        # Exclude questions already reviewed today from SRS counts
        available_pool = [q for q in question_pool if q.get('learning_data', {}).get('last_reviewed') != today_str]

        # Calculate stats based on the final pool
        due_count = len([q for q in available_pool if
                         'learning_data' in q and q['learning_data'].get('next_review_date', today_str) <= today_str])
        new_count = len([q for q in available_pool if 'learning_data' not in q])

        self.total_label.configure(text=f"Total Questions in Filter: {len(question_pool)}")

        if bookmarked_only:
            # For bookmarks, just show the total, as SRS stats aren't relevant
            self.due_label.configure(text="")
            self.new_label.configure(text="")
        else:
            self.due_label.configure(text=f"Due for Review: {due_count}")
            self.new_label.configure(text=f"New Questions: {new_count}")

    def start(self):
        try:
            num_total = int(self.num_total_entry.get() or self.num_total_entry.cget("placeholder_text"))
            self.result = {
                "total_questions": num_total,
                "sub_topic_filter": self.filter_menu.get()
            }
            self.destroy()
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number.")

    def get_config(self):
        self.master.wait_window(self)
        return self.result