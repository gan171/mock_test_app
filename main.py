# main.py (The final, clean version)

import json
import logging
import os
from datetime import date
from tkinter import messagebox

import customtkinter as ctk
import google.generativeai as genai
from dotenv import load_dotenv

from pages.dashboard_page import DashboardPage
from pages.learn_page import LearnPage
from pages.mock_test_page import MockTestPage
from pages.post_test_review_page import PostTestReviewPage
from pages.processing_page import ProcessingPage
from pages.results_page import ResultsPage
from pages.review_page import ReviewPage
from pages.subject_page import SubjectPage
# Import all the pages from the 'pages' directory
from pages.welcome_page import WelcomePage
# --- Local Imports from our new structure ---
from services.ai_handler import AIHandler
from services.question_store import QuestionStore
# --- Setup Logging ---
from utils.helpers import resource_path

logging.basicConfig(
    filename=resource_path('logs/app_errors.log'),
    level=logging.ERROR,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# --- Configuration ---
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY or API_KEY == "YOUR_API_KEY":
    print("FATAL ERROR: GEMINI_API_KEY not found or not set in .env file.")
    exit()


class MockTestApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Ganesh's Study Hub")
        self.attributes('-fullscreen', True)
        self.bind("<Escape>", lambda event: self.quit())

        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        # --- Controller Attributes ---
        self.api_log_path = "data/api_usage.json"
        self.api_request_count = 0
        self.api_count_var = ctk.StringVar()

        self.ai_handler = AIHandler(controller=self)
        self.question_store = QuestionStore()

        self.current_subject = None
        self.extracted_data = {}
        self.batch_files = []
        self.current_batch_index = -1
        self.selected_option = ctk.StringVar()

        self.container = ctk.CTkFrame(self)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.frames = {}

        # This loop now references the imported page classes
        # Note: Added **services argument passing
        page_classes = {
            "WelcomePage": WelcomePage, "SubjectPage": SubjectPage,
            "ProcessingPage": ProcessingPage, "DashboardPage": DashboardPage,
            "LearnPage": LearnPage, "MockTestPage": MockTestPage,
            "ReviewPage": ReviewPage, "ResultsPage": ResultsPage,
            "PostTestReviewPage": PostTestReviewPage
        }

        # Pass services only to the pages that need them
        for page_name, F in page_classes.items():
            services = {}
            if page_name in ["SubjectPage", "ProcessingPage", "DashboardPage", "LearnPage", "MockTestPage",
                             "ReviewPage", "ResultsPage", "PostTestReviewPage"]:
                services["question_store"] = self.question_store
            if page_name in ["ProcessingPage", "LearnPage", "MockTestPage"]:
                services["ai_handler"] = self.ai_handler

            frame = F(parent=self.container, controller=self, **services)
            self.frames[page_name] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("WelcomePage")
        self.configure_gemini()
        self.load_or_reset_api_count()

    def show_frame(self, page_name, context=None):
        frame = self.frames[page_name]
        if hasattr(frame, 'on_show'):
            frame.on_show(context)
        frame.tkraise()

    def configure_gemini(self):
        try:
            genai.configure(api_key=API_KEY)
            model = genai.GenerativeModel('gemini-1.5-flash')
            self.ai_handler.configure_model(model)
        except Exception as e:
            logging.error(f"API Config Error: {e}")
            messagebox.showerror("API Error", f"API Config Error: {e}")

    def go_to_subject_page(self, subject):
        self.current_subject = subject
        self.frames["SubjectPage"].on_show()  # Call on_show to refresh data
        self.show_frame("SubjectPage")

    def go_to_processing_page(self, subject=None, is_batch=False):
        self.current_subject = subject
        self.frames["ProcessingPage"].prepare_for_add(subject, is_batch)
        self.show_frame("ProcessingPage")

    def go_to_learn_page(self, subject=None):
        self.current_subject = subject
        self.frames["LearnPage"].load_questions(subject)
        self.show_frame("LearnPage")

    def edit_specific_question(self, filename, origin_page_name):
        self.frames["ReviewPage"].set_origin(origin_page_name)
        self.frames["ReviewPage"].load_questions(self.current_subject)
        self.frames["ReviewPage"].jump_to_question(filename)
        self.show_frame("ReviewPage")

    def _save_api_count(self):
        try:
            os.makedirs("data", exist_ok=True)
            with open(self.api_log_path, "w") as f:
                data_to_save = {"date": str(date.today()), "count": self.api_request_count}
                json.dump(data_to_save, f)
        except Exception as e:
            logging.error(f"Could not save API count: {e}")

    def load_or_reset_api_count(self):
        today_str = str(date.today())
        try:
            with open(self.api_log_path, "r") as f:
                data = json.load(f)
            if data.get("date") == today_str:
                self.api_request_count = data.get("count", 0)
            else:
                self.api_request_count = 0
                self._save_api_count()
        except (FileNotFoundError, json.JSONDecodeError):
            self.api_request_count = 0
            self._save_api_count()
        self.api_count_var.set(f"API Calls Today: {self.api_request_count} / 50")

    def increment_api_count(self):
        self.api_request_count += 1
        self.api_count_var.set(f"API Calls Today: {self.api_request_count} / 50")
        self._save_api_count()

    def handle_test_interruption_and_show_results(self):
        """
        Called when an action (like deletion) forces a test to end prematurely.
        It safely cleans up the test page and navigates directly to the results.
        """
        mock_test_frame = self.frames["MockTestPage"]

        # Safely clean up the test page's state (timer, keyboard shortcuts)
        if hasattr(mock_test_frame, 'remove_key_bindings'):
            mock_test_frame.remove_key_bindings()
        if hasattr(mock_test_frame, 'stopwatch_job') and mock_test_frame.stopwatch_job:
            mock_test_frame.after_cancel(mock_test_frame.stopwatch_job)
            mock_test_frame.stopwatch_job = None

        # Get the results from the interrupted session
        session_results = mock_test_frame.session_results
        session_questions = mock_test_frame.session_questions
        origin_page = mock_test_frame.origin_page

        # Prepare and navigate to the Results Page
        self.frames["ResultsPage"].show_results(session_results, session_questions, origin_page)
        self.show_frame("ResultsPage")

# --- App Entry Point ---
if __name__ == "__main__":
    app = MockTestApp()
    app.mainloop()
