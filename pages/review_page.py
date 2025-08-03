# In file: pages/review_page.py
import logging

import customtkinter as ctk
from tkinter import messagebox
import os
from PIL import Image

from pages.base_page import Page
from services.question_store import QuestionStore
from theme import Theme
from utils.helpers import resource_path  # Make sure all helpers are imported


class ReviewPage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.question_store: QuestionStore = self.question_store
        self.all_questions = []
        self.filtered_questions = []
        self.current_index = 0
        self.correct_answer_var = ctk.StringVar()
        self.origin_page_name = None
        self.changes_saved = False
        self.question_was_deleted = False
        self.bookmark_filter_var = ctk.StringVar(value="off")

        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # --- Top Frame ---
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkButton(top_frame, text="< Back", command=self.go_back).pack(side="left")
        self.title_label = ctk.CTkLabel(top_frame, text="Manage Questions", font=ctk.CTkFont(**Theme.H2_FONT))
        self.title_label.pack(side="left", expand=True)

        # --- Filter Frame ---
        filter_frame = ctk.CTkFrame(self)
        filter_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        filter_frame.grid_columnconfigure(1, weight=1)
        self.search_entry = ctk.CTkEntry(filter_frame, placeholder_text="Search by keyword...")
        self.search_entry.grid(row=0, column=0, padx=10, pady=5)
        self.search_entry.bind("<KeyRelease>", self.apply_filters)
        self.subtopic_filter_menu = ctk.CTkOptionMenu(filter_frame, values=["All Sub-topics"],
                                                      command=self.apply_filters)
        self.subtopic_filter_menu.grid(row=0, column=1, padx=10, pady=5, sticky="ew")
        self.bookmark_checkbox = ctk.CTkCheckBox(filter_frame, text="Show Bookmarked Only",
                                                 variable=self.bookmark_filter_var, onvalue="on", offvalue="off",
                                                 command=self.apply_filters)
        self.bookmark_checkbox.grid(row=0, column=2, padx=10, pady=5)

        # --- Navigation Frame ---
        nav_frame = ctk.CTkFrame(self)
        nav_frame.grid(row=2, column=0, padx=20, pady=5, sticky="ew")
        nav_frame.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(nav_frame, text="< Previous", command=self.previous_question).grid(row=0, column=0, padx=10,
                                                                                         pady=5)
        self.counter_label = ctk.CTkLabel(nav_frame, text="Question 1/1", font=ctk.CTkFont(**Theme.SMALL_FONT))
        self.counter_label.grid(row=0, column=1)
        ctk.CTkButton(nav_frame, text="Next >", command=self.next_question).grid(row=0, column=2, padx=10, pady=5)

        # --- Content Frame ---
        self.content_frame = ctk.CTkScrollableFrame(self)
        self.content_frame.grid(row=3, column=0, padx=20, pady=10, sticky="nsew")
        self.content_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self.content_frame, text="Question Text:", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(anchor="w",
                                                                                                            padx=10,
                                                                                                            pady=(
                                                                                                            10, 0))
        self.question_text = ctk.CTkTextbox(self.content_frame, height=150, font=ctk.CTkFont(**Theme.TEXTBOX_FONT))
        self.question_text.pack(fill="x", expand=True, padx=10, pady=5)
        self.question_image_label = ctk.CTkLabel(self.content_frame, text="")  # Placeholder for visual question image
        self.question_image_label.pack(pady=5)
        ctk.CTkLabel(self.content_frame, text="Options:", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(anchor="w",
                                                                                                      padx=10,
                                                                                                      pady=(10, 0))
        self.option_entries = [ctk.CTkEntry(self.content_frame, font=ctk.CTkFont(**Theme.ENTRY_FONT)) for _ in range(4)]
        for entry in self.option_entries: entry.pack(fill="x", expand=True, padx=10, pady=5)
        ctk.CTkLabel(self.content_frame, text="Correct Answer:", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(anchor="w",
                                                                                                             padx=10,
                                                                                                             pady=(
                                                                                                             10, 0))
        radio_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        radio_frame.pack(fill="x", expand=True, padx=10, pady=5)
        for i in range(4): ctk.CTkRadioButton(radio_frame, text=f"Option {i + 1}", variable=self.correct_answer_var,
                                              value=str(i)).pack(side="left", padx=10, expand=True)
        ctk.CTkLabel(self.content_frame, text="Topic & Sub-topic:", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(
            anchor="w", padx=10, pady=(10, 0))
        tag_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        tag_frame.pack(fill="x", expand=True, padx=10, pady=5)
        tag_frame.grid_columnconfigure((1, 3), weight=1)
        ctk.CTkLabel(tag_frame, text="Topic:").grid(row=0, column=0, padx=5)
        self.topic_entry = ctk.CTkEntry(tag_frame, font=ctk.CTkFont(**Theme.ENTRY_FONT))
        self.topic_entry.grid(row=0, column=1, sticky="ew")
        ctk.CTkLabel(tag_frame, text="Sub-topic:").grid(row=0, column=2, padx=10)
        self.subtopic_entry = ctk.CTkEntry(tag_frame, font=ctk.CTkFont(**Theme.ENTRY_FONT))
        self.subtopic_entry.grid(row=0, column=3, sticky="ew")

        # --- Action Frame ---
        action_frame = ctk.CTkFrame(self)
        action_frame.grid(row=4, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkButton(action_frame, text="Save Changes", command=self.save_changes, fg_color=Theme.SUCCESS_COLOR).pack(
            side="right", padx=10, pady=10)
        ctk.CTkButton(action_frame, text="Delete Question", command=self.delete_question,
                      fg_color=Theme.ERROR_COLOR).pack(side="right", padx=10, pady=10)

    def set_origin(self, origin_page_name):
        self.origin_page_name = origin_page_name

    def load_questions(self, subject):
        self.title_label.configure(text=f"Manage: {subject}")
        all_subject_questions = self.question_store.get_all_questions(topic_filter=subject)
        sub_topics = sorted(list(set(
            (q.get("sub_topic") or "").strip() for q in all_subject_questions if (q.get("sub_topic") or "").strip())))
        self.subtopic_filter_menu.configure(values=["All Sub-topics"] + sub_topics)
        self.subtopic_filter_menu.set("All Sub-topics")
        self.search_entry.delete(0, "end")
        self.bookmark_filter_var.set("off")
        self.apply_filters()

    def apply_filters(self, event=None):
        search_term = self.search_entry.get().lower()
        subtopic_filter = self.subtopic_filter_menu.get()
        bookmarked_only = self.bookmark_filter_var.get() == "on"
        base_questions = self.question_store.get_all_questions(topic_filter=self.controller.current_subject,
                                                               bookmarked_only=bookmarked_only)
        final_filtered_list = base_questions
        if subtopic_filter != "All Sub-topics":
            final_filtered_list = [q for q in final_filtered_list if (q.get("sub_topic") or "") == subtopic_filter]
        if search_term:
            final_filtered_list = [q for q in final_filtered_list if search_term in q.get("question_text", "").lower()]
        self.filtered_questions = final_filtered_list
        self.current_index = 0
        self.display_current_question()

    def display_current_question(self):
        # Hide previous image
        self.question_image_label.configure(image=None)
        self.question_image_label.pack_forget()

        if not self.filtered_questions:
            self.question_text.delete("1.0", "end")
            self.question_text.insert("1.0", "No questions match filter.")
            for entry in self.option_entries: entry.configure(state="normal"); entry.delete(0, "end")
            self.topic_entry.delete(0, "end");
            self.subtopic_entry.delete(0, "end")
            self.counter_label.configure(text="Question 0/0")
            return

        self.counter_label.configure(text=f"Question {self.current_index + 1}/{len(self.filtered_questions)}")
        q_data = self.filtered_questions[self.current_index]

        self.question_text.delete("1.0", "end")
        self.question_text.insert("1.0", q_data.get("question_text", ""))

        q_img_path = q_data.get("question_image_path")
        if q_img_path and os.path.exists(resource_path(q_img_path)):
            self.question_image_label.pack(pady=5)
            try:
                img = Image.open(resource_path(q_img_path))
                img.thumbnail((400, 400))
                ctk_img = ctk.CTkImage(img, size=img.size)
                self.question_image_label.configure(image=ctk_img)
            except Exception as e:
                logging.error(f"Review Page: Could not load question image {q_img_path}: {e}")

        options = q_data.get("options", [])
        is_visual = q_data.get("options_are_visual")
        for i, entry in enumerate(self.option_entries):
            entry.configure(state="normal")
            entry.delete(0, "end")
            if i < len(options):
                if is_visual:
                    entry.insert(0, f"[Visual Option {i + 1}]")
                    entry.configure(state="disabled")
                else:
                    entry.insert(0, options[i])

        self.correct_answer_var.set(str(q_data.get("correct_answer_index", 0)))
        self.topic_entry.delete(0, "end");
        self.topic_entry.insert(0, q_data.get("topic", ""))
        self.subtopic_entry.delete(0, "end");
        self.subtopic_entry.insert(0, q_data.get("sub_topic", ""))

    def next_question(self):
        if self.current_index < len(self.filtered_questions) - 1:
            self.current_index += 1
            self.display_current_question()

    def previous_question(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.display_current_question()

        # In file: pages/review_page.py
        # Inside the ReviewPage class

        # In file: pages/review_page.py
        # Inside the ReviewPage class

        # In file: pages/review_page.py
        # Inside the ReviewPage class

        # In file: pages/review_page.py
        # Inside the ReviewPage class

        # In file: pages/review_page.py
        # Inside the ReviewPage class

    def save_changes(self):
        if not self.filtered_questions:
            return

        # 1. Get the unique filename of the question being edited to find it again later
        q_data_to_update = self.filtered_questions[self.current_index]
        current_filename = q_data_to_update.get('filename')

        # 2. Update the dictionary with the new data from the UI fields
        q_data_to_update.update({
            "question_text": self.question_text.get("1.0", "end-1c").strip(),
            "correct_answer_index": int(self.correct_answer_var.get()),
            "topic": self.topic_entry.get().strip(),
            "sub_topic": self.subtopic_entry.get().strip()
        })

        # Only update options text for non-visual questions
        if not q_data_to_update.get("options_are_visual"):
            q_data_to_update["options"] = [entry.get().strip() for entry in self.option_entries]

        # 3. Save the updated data to the database (our source of truth)
        success, _ = self.question_store.save_question(q_data_to_update)

        if success:
            messagebox.showinfo("Success", f"Changes saved for\n'{current_filename}'")
            self.changes_saved = True

            # --- THIS IS THE NEW, ROBUST LOGIC ---
            # 4. Re-run the filters to get a fresh list directly from the database
            self.apply_filters()

            # 5. After the list is refreshed, jump back to the question you just edited.
            # We use self.after to ensure the list has time to update before we jump.
            self.after(50, lambda: self.jump_to_question(current_filename))

        else:
            messagebox.showerror("Error", "Could not save changes.")

    def delete_question(self):
        if not self.filtered_questions: return
        filename = self.filtered_questions[self.current_index].get('filename')
        if not messagebox.askyesno("Confirm", f"Delete this question?\n\n'{filename}'"): return

        if self.question_store.delete_question(filename):
            messagebox.showinfo("Success", "Question deleted.")
            self.question_was_deleted = True
            self.load_questions(self.controller.current_subject)
        else:
            messagebox.showerror("Error", "Could not delete file.")

    def jump_to_question(self, filename):
        # When jumping, we first need to clear all filters to find the question
        self.subtopic_filter_menu.set("All Sub-topics")
        self.search_entry.delete(0, "end")
        self.bookmark_filter_var.set("off")

        # Load the unfiltered list
        self.filtered_questions = self.question_store.get_all_questions(topic_filter=self.controller.current_subject)

        for i, q_data in enumerate(self.filtered_questions):
            if q_data.get('filename') == filename:
                self.current_index = i
                self.display_current_question()
                return

        # In file: pages/review_page.py
        # Inside the ReviewPage class

    def go_back(self):
        if self.origin_page_name == "MockTestPage":
            context = {}
            if self.question_was_deleted:
                messagebox.showinfo("Session Ended", "The question was deleted. Your test session will now end.")
                self.controller.handle_test_interruption_and_show_results()
                return  # Stop here
            elif self.changes_saved:
                # --- THIS IS THE FIX ---
                # Now it sends the filename of the question you just edited
                context["question_edited"] = True
                context["edited_filename"] = self.filtered_questions[self.current_index].get('filename')

            self.controller.show_frame("MockTestPage", context=context)
        else:
            self.controller.go_to_subject_page(self.controller.current_subject)

        # Reset flags for the next time
        self.origin_page_name = None
        self.changes_saved = False
        self.question_was_deleted = False