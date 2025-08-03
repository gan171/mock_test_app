# In file: pages/post_test_review_page.py
import logging
import os

import customtkinter as ctk
from PIL import Image

from pages.base_page import Page
from services.question_store import QuestionStore
from theme import Theme
from utils.helpers import format_text, resource_path


class PostTestReviewPage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.question_store: QuestionStore = self.question_store

        # --- NEW: Load bookmark icons ---
        try:
            self.star_outline_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/star_outline.png")),
                                                  size=(24, 24))
            self.star_filled_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/star_filled.png")),
                                                 size=(24, 24))
        except Exception as e:
            logging.error(f"Could not load bookmark icons for review page: {e}")
            self.star_outline_icon, self.star_filled_icon = None, None

        # --- UI Layout ---
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top_frame = ctk.CTkFrame(self)
        top_frame.grid(row=0, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        ctk.CTkButton(top_frame, text="< Back to Results", command=self.go_back).pack(side="left")
        ctk.CTkLabel(top_frame, text="Incorrect Answers Review", font=ctk.CTkFont(**Theme.H2_FONT)).pack(side="left",
                                                                                                         expand=True)

        self.question_list_frame = ctk.CTkScrollableFrame(self, label_text="Incorrect Questions", width=300)
        self.question_list_frame.grid(row=1, column=0, padx=10, pady=10, sticky="ns")

        self.details_frame = ctk.CTkScrollableFrame(self)
        self.details_frame.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
        self.details_frame.grid_columnconfigure(0, weight=1)

        # --- Details Panel ---
        self.question_title_frame = ctk.CTkFrame(self.details_frame, fg_color="transparent")
        self.question_title_frame.pack(fill="x", pady=(10, 0), padx=20)

        self.question_label = ctk.CTkLabel(self.question_title_frame, text="Click a question on the left.",
                                           font=ctk.CTkFont(**Theme.SUBTITLE_FONT), wraplength=700)
        self.question_label.pack(side="left", fill="x", expand=True)

        # --- NEW: Bookmark button in the review panel ---
        self.bookmark_button = ctk.CTkButton(self.question_title_frame, text="", image=self.star_outline_icon, width=30,
                                             fg_color="transparent", hover=False)
        self.bookmark_button.pack(side="left", padx=10)

        self.question_image_label = ctk.CTkLabel(self.details_frame, text="")
        self.options_display_frame = ctk.CTkFrame(self.details_frame, fg_color="transparent")
        self.explanation_display_frame = ctk.CTkFrame(self.details_frame, fg_color=("gray85", "gray17"))
        self.explanation_label = ctk.CTkLabel(self.explanation_display_frame, text="", wraplength=650, justify="left")

        self.question_image_label.pack(pady=10, padx=10)
        self.options_display_frame.pack(fill="x", expand=True, padx=20, pady=10)

    def load_review_session(self, session_questions, session_results, origin_page):
        self.origin_page = origin_page
        self.controller.show_frame("PostTestReviewPage")

        for widget in self.question_list_frame.winfo_children():
            widget.destroy()

        incorrect_questions = []
        for i, q in enumerate(session_questions):
            if i in session_results and not session_results[i]["correct"]:
                incorrect_questions.append((q, session_results[i]))

        if not incorrect_questions:
            ctk.CTkLabel(self.question_list_frame, text="No incorrect answers!").pack(pady=10)
            return

        for q_data, result_data in incorrect_questions:
            # --- FIX: Use 'question_text' for the button label ---
            q_text = q_data.get("question_text", "Visual Question")
            if len(q_text) > 40: q_text = q_text[:37] + "..."

            btn = ctk.CTkButton(self.question_list_frame, text=q_text,
                                command=lambda q=q_data, r=result_data: self._display_question_details(q, r))
            btn.pack(fill="x", padx=5, pady=5)

    def _on_bookmark_click(self):
        # This is the logic that toggles the bookmark
        if not self.current_question_data: return
        question_id = self.current_question_data.get("id")
        if not question_id: return

        new_status = self.question_store.toggle_bookmark_status(question_id)
        if new_status is not None:
            icon_to_show = self.star_filled_icon if new_status == 1 else self.star_outline_icon
            self.bookmark_button.configure(image=icon_to_show)
            self.bookmark_button.image = icon_to_show
            self.current_question_data['is_bookmarked'] = new_status

        # In file: pages/post_test_review_page.py
        # Inside the PostTestReviewPage class

    def _display_question_details(self, q_data, result_data):
        # Store the current question's data so the bookmark button can access it
        self.current_question_data = q_data
        self.bookmark_button.configure(command=self._on_bookmark_click)

        # --- Your bookmarking logic is correct ---
        # Set the correct initial star icon based on the question's status
        is_bookmarked = q_data.get('is_bookmarked', 0)
        icon_to_show = self.star_filled_icon if is_bookmarked else self.star_outline_icon
        self.bookmark_button.configure(image=icon_to_show)
        self.bookmark_button.image = icon_to_show  # Keep a strong reference

        # --- Standard Cleanup ---
        self.question_image_label.pack_forget()
        self.explanation_display_frame.pack_forget()
        for widget in self.options_display_frame.winfo_children():
            widget.destroy()

        # --- Display Question Image (with robust path handling) ---
        relative_image_path = q_data.get("question_image_path")
        if relative_image_path:
            absolute_image_path = resource_path(relative_image_path)  # Use helper
            if os.path.exists(absolute_image_path):
                self.question_image_label.pack(pady=10, padx=10)
                try:
                    pil_image = Image.open(absolute_image_path)
                    pil_image.thumbnail((600, 600))
                    ctk_image = ctk.CTkImage(pil_image, size=pil_image.size)
                    self.question_image_label.configure(image=ctk_image)
                except Exception as e:
                    self.question_image_label.configure(text="[Image not found]", image=None)

        # Display Question Text
        self.question_label.configure(text=format_text(q_data.get("question_text", "")))

        # Display Options with Highlighting
        options = q_data.get("options", [])
        correct_index = q_data.get("correct_answer_index")
        user_choice_index = result_data.get("user_choice_index")

        for i, opt_data in enumerate(options):
            text_to_display = f"Option {i + 1} (Visual)" if isinstance(opt_data, dict) else format_text(opt_data)
            text_color = ctk.ThemeManager.theme["CTkLabel"]["text_color"]
            prefix = "●"

            if i == correct_index:
                text_color = "lightgreen"
                prefix = "✓ Correct Answer:"
            elif i == user_choice_index:
                text_color = "tomato"
                prefix = f"✗ Your Answer:"

            ctk.CTkLabel(self.options_display_frame, text=f"{prefix} {text_to_display}", text_color=text_color,
                         font=ctk.CTkFont(**Theme.SMALL_FONT), wraplength=700, justify="left").pack(anchor="w",
                                                                                                    padx=20, pady=5)

        # Display Explanation
        self.explanation_display_frame.pack(fill="x", expand=True, padx=20, pady=20)
        ctk.CTkLabel(self.explanation_display_frame, text="Explanation",
                     font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(anchor="w", padx=10, pady=(5, 0))
        self.explanation_label.pack(anchor="w", padx=10, pady=10)
        self.explanation_label.configure(text=q_data.get("explanation", "No explanation available."))

    def go_back(self):
        self.controller.show_frame("ResultsPage")