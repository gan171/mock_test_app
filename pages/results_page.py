# In file: pages/results_page.py
from datetime import date

import customtkinter as ctk
from pages.base_page import Page
from theme import Theme


class ResultsPage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.session_questions = []
        self.session_results = {}
        self.origin_page = ""

        ctk.CTkLabel(self, text="Session Results", font=ctk.CTkFont(**Theme.TITLE_FONT)).pack(pady=40)
        self.score_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(**Theme.H2_FONT))
        self.score_label.pack(pady=10)
        self.accuracy_label = ctk.CTkLabel(self, text="", font=ctk.CTkFont(**Theme.H2_FONT))
        self.accuracy_label.pack(pady=10)

        # --- New button to trigger the review page ---
        self.review_button = ctk.CTkButton(self, text="Review Incorrect Answers", height=40,
                                           fg_color=Theme.INFO_COLOR, command=self.review_incorrect)
        self.review_button.pack(pady=20)

        self.back_button = ctk.CTkButton(self, text="< Back to Subject Hub", command=self.go_back, height=40)
        self.back_button.pack(pady=20)

    def show_results(self, results, session_questions, origin_page):
        self.session_results = results
        self.session_questions = session_questions
        self.origin_page = origin_page

        if not results:
            self.score_label.configure(text="No questions answered.")
            self.accuracy_label.configure(text="")
            self.review_button.pack_forget()  # Hide button if no results
            return

        results_list = list(results.values())
        score = sum(1 for res in results_list if res["correct"])
        total_q = len(results_list)
        incorrect_count = total_q - score

        self.score_label.configure(text=f"Your Score: {score} / {total_q}")
        accuracy = (score / total_q) * 100 if total_q > 0 else 0
        self.accuracy_label.configure(text=f"Accuracy: {accuracy:.2f}%")

        # Show or hide the review button based on whether there were errors
        if incorrect_count > 0:
            self.review_button.pack(pady=20)
        else:
            self.review_button.pack_forget()

        if total_q > 0:
            summary = {"date": str(date.today()), "score": f"{score}/{total_q}", "accuracy": accuracy}
            self.question_store.save_session_summary(summary)

    def review_incorrect(self):
        # Call the new page, passing it the data it needs
        self.controller.frames["PostTestReviewPage"].load_review_session(
            self.session_questions, self.session_results, self.origin_page
        )

    def go_back(self):
        if self.origin_page == "SubjectPage":
            self.controller.go_to_subject_page(self.controller.current_subject)
        else:
            self.controller.show_frame("WelcomePage")