# In file: pages/learn_page.py
from random import random

import customtkinter as ctk
from tkinter import simpledialog
import threading
import logging
import random

from pages.base_page import Page
from services.question_store import QuestionStore
from theme import Theme
from utils.helpers import format_text


class LearnPage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.all_questions = []
        self.current_index = 0
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkButton(top_frame, text="< Back to Subject Hub", command=self.go_back).pack(side="left")
        self.title_label = ctk.CTkLabel(top_frame, text="Learn: ", font=ctk.CTkFont(**Theme.H2_FONT))
        self.title_label.pack(side="left", expand=True)
        ctk.CTkButton(top_frame, text="Edit This Card", fg_color="transparent", text_color="cyan", hover=False,
                      command=self.edit_current_card).pack(side="right")

        nav_frame = ctk.CTkFrame(self)
        nav_frame.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        nav_frame.grid_columnconfigure(1, weight=1)
        ctk.CTkButton(nav_frame, text="< Previous", command=self.previous_card).grid(row=0, column=0, padx=10, pady=5)
        self.counter_label = ctk.CTkLabel(nav_frame, text="Card 1/1", font=ctk.CTkFont(**Theme.SMALL_FONT))
        self.counter_label.grid(row=0, column=1)
        ctk.CTkButton(nav_frame, text="Next >", command=self.next_card).grid(row=0, column=2, padx=10, pady=5)

        content_frame = ctk.CTkScrollableFrame(self)
        content_frame.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        content_frame.grid_columnconfigure(0, weight=1)

        self.question_label = ctk.CTkLabel(content_frame, text="", wraplength=800,
                                           font=ctk.CTkFont(**Theme.SUBTITLE_FONT))
        self.question_label.pack(pady=20, padx=20, fill="x")
        self.options_frame = ctk.CTkFrame(content_frame, fg_color="transparent")
        self.options_frame.pack(fill="x", expand=True, padx=20, pady=10)

        self.explanation_frame = ctk.CTkFrame(content_frame, fg_color=("gray85", "gray17"))
        self.explanation_frame.pack(fill="x", expand=True, padx=20, pady=10)
        ctk.CTkLabel(self.explanation_frame, text="AI Explanation", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(
            anchor="w", padx=10, pady=(5, 0))
        self.explanation_label = ctk.CTkLabel(self.explanation_frame, text="", wraplength=750, justify="left",
                                              font=ctk.CTkFont(**Theme.ENTRY_FONT))
        self.explanation_label.pack(anchor="w", padx=10, pady=10)

        self.note_frame = ctk.CTkFrame(content_frame, fg_color=("gray85", "gray17"))
        self.note_frame.pack(fill="x", expand=True, padx=20, pady=10)
        ctk.CTkLabel(self.note_frame, text="My Personal Note", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(anchor="w",
                                                                                                           padx=10,
                                                                                                           pady=(5, 0))
        self.note_label = ctk.CTkLabel(self.note_frame, text="", wraplength=750, justify="left",
                                       font=ctk.CTkFont(**Theme.ENTRY_FONT, slant="italic"))
        self.note_label.pack(anchor="w", padx=10, pady=10)

        ctk.CTkButton(self, text="Add/Edit Note", command=self.add_edit_note, height=40).grid(row=3, column=0, pady=20)

    def go_back(self):
        self.controller.go_to_subject_page(self.controller.current_subject)

    def load_questions(self, subject):
        self.title_label.configure(text=f"Learn: {subject}")
        self.all_questions = self.question_store.get_all_questions(topic_filter=subject)
        random.shuffle(self.all_questions)
        self.current_index = 0
        self.display_current_card()

    def display_current_card(self):
        for widget in self.options_frame.winfo_children(): widget.destroy()
        if not self.all_questions:
            self.question_label.configure(text="No questions found for this subject.")
            # ... rest of the block ...
            return

        self.counter_label.configure(text=f"Card {self.current_index + 1}/{len(self.all_questions)}")
        q_data = self.all_questions[self.current_index]

        # --- FIX: Use 'question_text' key here ---
        self.question_label.configure(text=format_text(q_data.get("question_text", "")))

        correct_index = q_data.get("correct_answer_index", 0)
        options = q_data.get("options", [])

        for i, opt_text in enumerate(options):
            color = "lightgreen" if i == correct_index else "white"
            # Handle visual options gracefully
            display_text = f"Option {i+1} (Visual)" if isinstance(opt_text, dict) else format_text(opt_text)
            ctk.CTkLabel(self.options_frame, text=f"● {display_text}", text_color=color,
                         font=ctk.CTkFont(**Theme.SMALL_FONT), wraplength=750, justify="left").pack(anchor="w", padx=20,
                                                                                                    pady=5)

    def fetch_and_display_explanation(self, q_data):
        explanation = self.ai_handler.get_explanation(q_data)
        if explanation:
            q_data['explanation'] = explanation
            # --- FIX: Create a temporary, thread-safe store to save the data ---
            temp_store = QuestionStore()
            temp_store.save_question(q_data)
            self.after(0, lambda: self.explanation_label.configure(text=explanation))
        else:
            error_message = "Could not fetch explanation. API limit may be reached."
            self.after(0, lambda: self.explanation_label.configure(text=error_message))

    def next_card(self):
        if self.current_index < len(self.all_questions) - 1:
            self.current_index += 1
            self.display_current_card()

    def previous_card(self):
        if self.current_index > 0:
            self.current_index -= 1
            self.display_current_card()

    def edit_current_card(self):
        if not self.all_questions: return
        filename = self.all_questions[self.current_index]['filename']
        self.controller.edit_specific_question(filename, origin_page_name="LearnPage")

    def add_edit_note(self):
        if not self.all_questions: return

        q_data = self.all_questions[self.current_index]
        current_note = q_data.get("personal_note", "")

        new_note = simpledialog.askstring("Personal Note", "Enter your note for this question:",
                                          initialvalue=current_note, parent=self)

        if new_note is not None:
            q_data["personal_note"] = new_note
            self.question_store.save_question(q_data, q_data['filename'])
            self.display_current_card()
