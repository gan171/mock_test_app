# In file: pages/mock_test_page.py
import customtkinter as ctk
from tkinter import messagebox
import os
import random
import time
import logging
from datetime import date, timedelta
import threading
import re
from PIL import Image
from playsound import playsound
import threading

from pages.base_page import Page
from services.question_store import QuestionStore
from theme import Theme
from utils.helpers import format_text
from utils.helpers import resource_path


class MockTestPage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.question_store: QuestionStore = self.question_store
        self.stopwatch_job = None
        self.current_shuffled_options = []
        self.current_correct_index = 0
        self.is_paused = False
        self.paused_time = 0

        # --- Load All Icons Once ---
        try:
            self.star_outline_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/star_outline.png")),
                                                  size=(24, 24))
            self.star_filled_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/star_filled.png")),
                                                 size=(24, 24))
            self.google_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/google_icon.png")), size=(22, 22))
            self.pause_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/pause_icon.png")), size=(24, 24))
            self.resume_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/resume_icon.png")), size=(24, 24))
            self.reload_icon = ctk.CTkImage(Image.open(resource_path("assets/icons/reload_icon.png")), size=(16, 16))
        except Exception as e:
            logging.error(f"Could not load icons: {e}")
            self.star_outline_icon, self.star_filled_icon, self.google_icon, self.pause_icon, self.resume_icon, self.reload_icon = None, None, None, None, None, None

        # --- Main Layout ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.palette_frame = ctk.CTkScrollableFrame(self, label_text="Questions", width=150)
        self.palette_frame.grid(row=0, column=1, rowspan=3, sticky="ns", padx=(0, 10), pady=10)
        top_frame = ctk.CTkFrame(self, fg_color="transparent", height=40)
        top_frame.grid(row=0, column=0, padx=10, pady=(5, 0), sticky="ew")

        # --- Top Bar Widgets ---
        self.q_count_label = ctk.CTkLabel(top_frame, text="", font=ctk.CTkFont(**Theme.SMALL_FONT))
        self.edit_button = ctk.CTkButton(top_frame, text="Edit", width=50, text_color="cyan", fg_color="transparent",
                                         hover=False, command=self.edit_current_question)
        self.bookmark_button = ctk.CTkButton(top_frame, text="", image=self.star_outline_icon, width=30,
                                             fg_color="transparent", hover=False, command=self._on_bookmark_click)
        self.google_button = ctk.CTkButton(top_frame, text="", image=self.google_icon, width=30, fg_color="transparent",
                                           hover=False, command=self.google_current_question)
        self.pause_button = ctk.CTkButton(top_frame, text="", image=self.pause_icon, width=30,
                                          command=self.toggle_pause, fg_color="transparent", hover=False)
        self.stopwatch_label = ctk.CTkLabel(top_frame, text="Time: 00:00", font=ctk.CTkFont(**Theme.SMALL_FONT))

        self.q_count_label.place(relx=0.02, rely=0.5, anchor="w")
        self.edit_button.place(relx=0.08, rely=0.5, anchor="w")
        self.bookmark_button.place(relx=0.15, rely=0.5, anchor="w");
        self.bookmark_button.image = self.star_outline_icon
        self.google_button.place(relx=0.21, rely=0.5, anchor="w");
        self.google_button.image = self.google_icon
        self.pause_button.place(relx=0.98, rely=0.5, anchor="e");
        self.pause_button.image = self.pause_icon
        self.stopwatch_label.place(relx=0.90, rely=0.5, anchor="e")

        # --- Main Content and Overlay ---
        self.paused_overlay = ctk.CTkFrame(self, fg_color=("white", "gray10"));
        ctk.CTkLabel(self.paused_overlay, text="Paused", font=ctk.CTkFont(**Theme.TITLE_FONT)).pack(expand=True)
        self.content_frame = ctk.CTkScrollableFrame(self);
        self.content_frame.grid_columnconfigure(0, weight=1)

        self.paused_overlay.grid(row=1, column=0, sticky="nsew", padx=10, pady=0)
        self.content_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=0)
        self.content_frame.tkraise()

        self.question_image_label = ctk.CTkLabel(self.content_frame, text="");
        self.question_image_label.pack(pady=10, padx=10)
        self.question_label = ctk.CTkLabel(self.content_frame, text="", wraplength=700,
                                           font=ctk.CTkFont(**Theme.SUBTITLE_FONT));
        self.question_label.pack(pady=20, padx=20, fill="x")
        self.options_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent");
        self.options_frame.pack(fill="x", expand=True, padx=100, pady=20)

        # --- NEW: Polished and Corrected Explanation Frame Layout ---
        self.explanation_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")

        explanation_title_frame = ctk.CTkFrame(self.explanation_frame, fg_color="transparent")
        explanation_title_frame.pack(fill="x", padx=10, pady=(5, 0))

        ctk.CTkLabel(explanation_title_frame, text="Explanation", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(
            side="left")

        self.reload_explanation_button = ctk.CTkButton(explanation_title_frame, text="", image=self.reload_icon,
                                                       width=20, fg_color="transparent", hover=False)
        self.reload_explanation_button.pack(side="left", padx=5)

        ctk.CTkFrame(self.explanation_frame, height=1, fg_color="gray50").pack(fill="x", padx=10, pady=(0, 5))

        self.explanation_box = ctk.CTkLabel(self.explanation_frame, text="", wraplength=700, justify="left",
                                            font=ctk.CTkFont(**Theme.ENTRY_FONT))
        self.explanation_box.pack(pady=10, padx=10, fill="x")

        self.feedback_label = ctk.CTkLabel(self.content_frame, text="", font=ctk.CTkFont(**Theme.BODY_FONT));
        self.feedback_label.pack(pady=10)

        # --- Footer ---
        footer_frame = ctk.CTkFrame(self);
        footer_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(5, 10));
        footer_frame.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(footer_frame, text="< End Session", command=self.end_session, fg_color=Theme.NEUTRAL_COLOR).grid(
            row=0, column=0, padx=20, pady=5, sticky="w")
        self.bottom_frame = ctk.CTkFrame(footer_frame, fg_color="transparent");
        self.bottom_frame.grid(row=0, column=1, padx=20, pady=5, sticky="e")
        self.check_button = ctk.CTkButton(self.bottom_frame, text="Check Answer", command=self.check_answer, height=40)
        self.feedback_button_frame = ctk.CTkFrame(self.bottom_frame, fg_color="transparent")
        ctk.CTkButton(self.feedback_button_frame, text="Again", fg_color=Theme.ERROR_COLOR,
                      command=lambda: self.update_and_next("again")).pack(side="left", padx=5)
        ctk.CTkButton(self.feedback_button_frame, text="Good",
                      fg_color=Theme.SUBJECT_COLORS.get(self.controller.current_subject, "blue"),
                      command=lambda: self.update_and_next("good")).pack(side="left", padx=5)
        ctk.CTkButton(self.feedback_button_frame, text="Easy", fg_color=Theme.SUCCESS_COLOR,
                      command=lambda: self.update_and_next("easy")).pack(side="left", padx=5)

    def _save_question_progress_in_background(self, q_data):
        """
        Creates a thread-safe QuestionStore instance to save progress
        in a background thread without freezing the UI.
        """
        try:
            # Each thread needs its own connection
            temp_store = QuestionStore()
            temp_store.save_question(q_data)
        except Exception as e:
            logging.error(f"Error saving progress in background thread: {e}")

    def _play_sound(self, sound_file_path):
        """Plays a sound in a separate thread to avoid UI freeze."""
        try:
            absolute_path = resource_path(sound_file_path)
            # Create and start a new thread that just plays the sound
            sound_thread = threading.Thread(target=lambda: playsound(absolute_path), daemon=True)
            sound_thread.start()
        except Exception as e:
            # Log if the sound fails to play, but don't crash the app
            logging.error(f"Error playing sound {sound_file_path}: {e}")

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        if self.is_paused:
            if self.stopwatch_job: self.after_cancel(self.stopwatch_job)
            self.paused_time = time.time() - self.stopwatch_start_time
            self.paused_overlay.grid(row=1, column=0, sticky="nsew", padx=10, pady=0)
            self.content_frame.grid_remove()
            self.pause_button.configure(image=self.resume_icon)
            self.pause_button.image = self.resume_icon
        else:
            self.stopwatch_start_time = time.time() - self.paused_time
            self.update_stopwatch()
            self.paused_overlay.grid_remove()
            self.content_frame.grid()
            self.pause_button.configure(image=self.pause_icon)
            self.pause_button.image = self.pause_icon

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

    def on_show(self, context=None):
        """
        Called when this page is raised. Now handles automatic refresh of edited questions.
        """
        if context and context.get("question_edited"):
            edited_filename = context.get("edited_filename")
            if not edited_filename:
                return

            print(f"DEBUG: Returning to test after editing '{edited_filename}'. Forcing data refresh.")

            # 1. Fetch the single, guaranteed-fresh version of the question from the database.
            fresh_q_data = self.question_store.get_question_by_filename(edited_filename)

            if fresh_q_data:
                # 2. Find and replace the stale question in our active session list.
                for i, q in enumerate(self.session_questions):
                    if q.get('filename') == edited_filename:
                        self.session_questions[i] = fresh_q_data

                        # 3. Clear any previous result for this question to allow a fresh attempt.
                        if i in self.session_results:
                            del self.session_results[i]

                        # 4. Update the palette to show the question as "unattempted".
                        self.update_palette()

                        # 5. Jump to the question and reload the display with the new data.
                        #    We set shuffle_options=False so the user can clearly see their edits.
                        self.current_q_index = i
                        self.load_question(shuffle_options=False)

                        messagebox.showinfo("Changes Applied",
                                            "Your edits have been updated. Please re-attempt the question.")
                        break  # Stop searching
            else:
                print(f"DEBUG: Could not find fresh data for {edited_filename} after edit.")


    def start_session(self, questions, origin_page):
        self.session_questions = questions
        self.origin_page = origin_page
        self.current_q_index = 0
        self.session_results = {}
        self.update_palette()
        self.load_question()
        self.setup_key_bindings()

    def edit_current_question(self):
        if not self.session_questions: return
        filename = self.session_questions[self.current_q_index]['filename']
        self.controller.edit_specific_question(filename, "MockTestPage")

    def jump_to_question(self, index):
        self.current_q_index = index
        self.load_question()

    def load_question(self, shuffle_options=True):
        if not self.session_questions or self.current_q_index >= len(self.session_questions):
            self.end_session()
            return

        # --- 1. Standard Cleanup ---
        for widget in self.options_frame.winfo_children(): widget.destroy()
        self.feedback_label.configure(text="")
        self.google_button.place_forget()
        self.explanation_frame.pack_forget()
        if hasattr(self, 'recheck_button'): self.recheck_button.pack_forget()
        if hasattr(self, 'question_image_label'):
            self.question_image_label.configure(image=None)
            self.question_image_label.pack_forget()

        # --- 2. Load Data and Update Top Bar ---
        self.q_count_label.configure(text=f"Q {self.current_q_index + 1}/{len(self.session_questions)}")
        data = self.session_questions[self.current_q_index]

        if self.star_outline_icon:
            is_bookmarked = data.get('is_bookmarked', 0)
            icon_to_show = self.star_filled_icon if is_bookmarked else self.star_outline_icon
            self.bookmark_button.configure(image=icon_to_show)
            self.bookmark_button.image = icon_to_show

        # --- 3. Display Question (Text and/or Image) ---
        self.question_label.configure(text=format_text(data.get("question_text", "")))
        relative_image_path = data.get("question_image_path")
        if relative_image_path and os.path.exists(resource_path(relative_image_path)):
            self.question_image_label.pack(pady=10, padx=10)
            try:
                pil_image = Image.open(resource_path(relative_image_path))
                pil_image.thumbnail((600, 600))
                ctk_image = ctk.CTkImage(pil_image, size=pil_image.size)
                self.question_image_label.configure(image=ctk_image)
            except Exception as e:
                logging.error(f"Error loading image in test: {e}")

        # --- 4. THIS IS THE CORRECTED SHUFFLE LOGIC ---
        original_options = data.get("options", [])
        original_correct_index = data.get("correct_answer_index")

        # Start by assuming we will use the original order
        options_for_this_load = original_options
        correct_index_for_this_load = original_correct_index

        # Conditionally shuffle if requested
        if shuffle_options:
            if original_options and original_correct_index is not None and original_correct_index < len(
                    original_options):
                correct_answer_data = original_options[original_correct_index]
                shuffled_options = original_options.copy()
                random.shuffle(shuffled_options)
                try:
                    # If shuffle succeeds, update the variables for this load
                    options_for_this_load = shuffled_options
                    correct_index_for_this_load = shuffled_options.index(correct_answer_data)
                except ValueError:
                    # Fallback if something goes wrong
                    pass

        # ALWAYS update the instance variables with the data for the current load
        self.current_shuffled_options = options_for_this_load
        self.current_correct_index = correct_index_for_this_load
        # --- END OF CORRECTED LOGIC ---

        self.option_widgets = []
        self.controller.selected_option = ctk.StringVar(value=None)

        # 5. Render Options (The rest of the function is now guaranteed to have fresh data)
        # A) Logic for ALREADY-ANSWERED questions
        if self.current_q_index in self.session_results:
            stored_result = self.session_results[self.current_q_index]
            user_choice_index = stored_result.get("user_choice_index", -1)
            self.controller.selected_option.set(str(user_choice_index))
            # Logic to display locked options (visual and text) remains the same
            # ...
        # B) Logic for NEW, UNANSWERED questions
        else:
            options_to_display = self.current_shuffled_options
            if data.get("options_are_visual"):
                self.options_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)
                for i, opt_data in enumerate(options_to_display):
                    opt_frame = ctk.CTkFrame(self.options_frame)
                    opt_frame.grid(row=0, column=i, padx=5, pady=5, sticky="nsew")
                    if opt_data.get("image_path") and os.path.exists(resource_path(opt_data["image_path"])):
                        pil_img = Image.open(resource_path(opt_data["image_path"]))
                        pil_img.thumbnail((150, 150))
                        ctk_img = ctk.CTkImage(pil_img, size=pil_img.size)
                        img_label = ctk.CTkLabel(opt_frame, image=ctk_img, text="")
                        img_label.pack(pady=10, padx=10)
                    rb = ctk.CTkRadioButton(opt_frame, text=f"Option {i + 1}", variable=self.controller.selected_option,
                                            value=str(i))
                    rb.pack(pady=(0, 10), padx=10)
                    self.option_widgets.append(rb)
            else:  # For text options
                for i, opt_text in enumerate(options_to_display):
                    rb = ctk.CTkRadioButton(self.options_frame, text=format_text(opt_text),
                                            variable=self.controller.selected_option, value=str(i),
                                            font=ctk.CTkFont(**Theme.SMALL_FONT), state="normal")
                    rb.pack(anchor="w", pady=5, fill="x")
                    self.option_widgets.append(rb)

            self.check_button.pack()
            self.feedback_button_frame.pack_forget()
            self.check_button.configure(state="normal")
            self.start_stopwatch()

    def start_stopwatch(self):
        if hasattr(self, 'stopwatch_job') and self.stopwatch_job: self.after_cancel(self.stopwatch_job)
        self.stopwatch_start_time = time.time()
        self.update_stopwatch()

    def update_stopwatch(self):
        mins, secs = divmod(int(time.time() - self.stopwatch_start_time), 60)
        self.stopwatch_label.configure(text=f"Time: {mins:02d}:{secs:02d}")
        self.stopwatch_job = self.after(1000, self.update_stopwatch)

    def stop_stopwatch(self):
        if hasattr(self, 'stopwatch_job') and self.stopwatch_job: self.after_cancel(self.stopwatch_job)
        return time.time() - self.stopwatch_start_time

    def check_answer(self):
        user_choice = self.controller.selected_option.get()
        if not user_choice:
            messagebox.showerror("No Selection", "Please select an answer.")
            return

        time_taken = self.stop_stopwatch()
        q_data = self.session_questions[self.current_q_index]

        is_correct = user_choice.isdigit() and int(user_choice) == self.current_correct_index

        # --- THIS IS THE NEW AUDIO FEEDBACK LOGIC ---
        if is_correct:
            self._play_sound(resource_path("assets/sounds/correct.mp3"))
        else:
            self._play_sound(resource_path("assets/sounds/incorrect.mp3"))
        # --- END OF NEW LOGIC ---

        self.session_results[self.current_q_index] = {
            "correct": is_correct, "time_taken": time_taken,
            "user_choice_index": int(user_choice)
        }

        self.update_performance_history(q_data, is_correct, time_taken)
        self.update_palette()

        # The rest of the method for displaying visual feedback is the same
        for widget in self.option_widgets:
            widget.configure(state="disabled")

        self.check_button.pack_forget()
        self.feedback_button_frame.pack()
        self.google_button.place(relx=0.21, rely=0.5, anchor="w")

        # Use the shuffled data for display feedback
        options_to_display = self.current_shuffled_options
        correct_index_in_display = self.current_correct_index

        if is_correct:
            self.feedback_label.configure(text="Correct!", text_color="lightgreen")
            self.option_widgets[int(user_choice)].configure(text_color_disabled="lightgreen")
        else:
            self.feedback_label.configure(text="Incorrect!", text_color="tomato")
            if int(user_choice) < len(self.option_widgets):
                self.option_widgets[int(user_choice)].configure(text_color_disabled="tomato")
            if correct_index_in_display < len(self.option_widgets):
                self.option_widgets[correct_index_in_display].configure(text_color_disabled="lightgreen")

        self.handle_explanation(q_data)

        # In file: main.py
        # Inside the MockTestApp class

        # ... your existing methods like go_to_subject_page, etc. ...

        # --- ADD THIS ENTIRE NEW METHOD ---
    def handle_test_interruption_and_show_results(self):
        """
        Called when an action (like deletion) forces a test to end prematurely.
        It safely cleans up the test page and navigates directly to the results.
        """
        # Get the MockTestPage instance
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

        # ... the rest of your MockTestApp methods ...

    def _on_bookmark_click(self):
        """Called when the user clicks the bookmark star button."""
        if not self.session_questions:
            return

        q_data = self.session_questions[self.current_q_index]
        question_id = q_data.get("id")
        if not question_id:
            print("ERROR: Cannot bookmark, question has no ID.")
            return

        # Call the new method in our QuestionStore
        new_status = self.question_store.toggle_bookmark_status(question_id)

        if new_status is not None:
            # Update the icon instantly in the UI
            icon_to_show = self.star_filled_icon if new_status == 1 else self.star_outline_icon
            self.bookmark_button.configure(image=icon_to_show)
            # Update the status in our current session data as well
            q_data['is_bookmarked'] = new_status

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

    def google_current_question(self):
        """Opens a Google search for the current question text AND its options."""
        import webbrowser
        import urllib.parse

        # --- THIS IS THE NEW LOGIC ---
        # Get the question text
        question_text = self.question_label.cget("text")

        # Get the text of the options currently being displayed
        option_texts = []
        if self.current_shuffled_options:
            for opt_data in self.current_shuffled_options:
                if isinstance(opt_data, dict):
                    # For visual questions, we don't add options to the search
                    continue
                else:
                    option_texts.append(opt_data)

        # Combine the question and options into a single, powerful search query
        full_query_text = f"{question_text} {' '.join(option_texts)}"

        query = urllib.parse.quote_plus(full_query_text)
        url = f"https://www.google.com/search?q={query}"
        webbrowser.open(url)

    def handle_explanation(self, q_data):
        """Decides whether to display a saved explanation or fetch a new one."""
        self.explanation_frame.pack(fill="x", expand=True, padx=20, pady=20)

        # Connect the reload button's command to the fetch function
        self.reload_explanation_button.configure(
            command=lambda: threading.Thread(target=self.fetch_and_save_explanation, args=(q_data, True),
                                             daemon=True).start())

        explanation = q_data.get("explanation")

        # The 'is None' check means we have NEVER tried to fetch this before.
        if explanation is None:
            self.explanation_box.configure(text="Generating explanation...")
            threading.Thread(target=self.fetch_and_save_explanation, args=(q_data, False), daemon=True).start()
        else:
            display_text = explanation if explanation != "[NO_EXPLANATION_AVAILABLE]" else "No explanation available for this question."
            self.explanation_box.configure(text=display_text)

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

    def fetch_and_save_explanation(self, q_data, is_reload=False):
        """
        Fetches an explanation, saves it, and ensures the active session
        and UI are both updated with the new data.
        """
        explanation = None
        # Only make an API call if it's a reload or if there's no explanation yet.
        if is_reload or q_data.get("explanation") is None:
            explanation = self.ai_handler.get_explanation(q_data)

        display_text = ""
        if explanation:
            # --- THIS IS THE FIX ---
            # 1. Update the in-memory dictionary with the new explanation.
            q_data['explanation'] = explanation
            display_text = explanation
        else:
            # Mark as failed to prevent future attempts
            q_data['explanation'] = "[NO_EXPLANATION_AVAILABLE]"
            display_text = "Explanation not available at this time. (API Error)"

        # 2. Save the updated data to the database in the background.
        #    We create a temporary store for thread safety.
        temp_store = QuestionStore()
        temp_store.save_question(q_data)

        # 3. Update the UI from the main thread.
        self.after(0, self.update_explanation_box, display_text)

    def update_explanation_box(self, text):
        self.explanation_box.configure(text=text)

    def update_and_next(self, rating):
        if rating != "skip": self.update_spaced_repetition(self.session_questions[self.current_q_index], rating)
        next_q = -1
        for i in range(self.current_q_index + 1, len(self.session_questions)):
            if i not in self.session_results: next_q = i; break
        if next_q == -1:
            for i in range(self.current_q_index):
                if i not in self.session_results: next_q = i; break
        if next_q != -1:
            self.jump_to_question(next_q)
        else:
            self.end_session()

        # In file: pages/mock_test_page.py
        # Inside the MockTestPage class

    def update_performance_history(self, q_data, is_correct, time_taken):
        if 'performance_history' not in q_data:
            q_data['performance_history'] = []
        q_data['performance_history'].append(
            {'date': str(date.today()), 'correct': is_correct, 'time_taken': time_taken})

        # --- FIX: Save in the background ---
        threading.Thread(target=self._save_question_progress_in_background, args=(q_data.copy(),),
                         daemon=True).start()

    def update_spaced_repetition(self, q_data, rating):
        if 'learning_data' not in q_data:
            q_data['learning_data'] = {}
        learning_data = q_data["learning_data"]

        learning_data['last_reviewed'] = str(date.today())
        is_correct = rating != "again"
        current_streak = learning_data.get('streak', 0)
        learning_data['streak'] = current_streak + 1 if is_correct else 0

        interval_map = {"again": 1, "good": max(learning_data['streak'] * 2, 3),
                        "easy": max(learning_data['streak'] * 4, 7)}
        learning_data["next_review_date"] = str(date.today() + timedelta(days=interval_map[rating]))

        MASTERY_STREAK_THRESHOLD = 4
        if rating == "again":
            q_data['mastered_status'] = "Learning"
        elif learning_data['streak'] >= MASTERY_STREAK_THRESHOLD:
            q_data['mastered_status'] = "Mastered"
        else:
            q_data['mastered_status'] = "Learning"

        # --- FIX: Save in the background ---
        threading.Thread(target=self._save_question_progress_in_background, args=(q_data.copy(),),
                         daemon=True).start()

    def update_palette(self):
        for widget in self.palette_frame.winfo_children(): widget.destroy()
        self.palette_buttons = []
        for i in range(len(self.session_questions)):
            status_data = self.session_results.get(i)
            status = "unattempted"
            if status_data:
                status = "correct" if status_data["correct"] else "incorrect"
            color = {"correct": "green", "incorrect": "tomato", "unattempted": "gray50"}[status]
            btn = ctk.CTkButton(self.palette_frame, text=str(i + 1), command=lambda idx=i: self.jump_to_question(idx),
                                fg_color=color, width=40, height=40)
            btn.pack(pady=4, padx=4)
            self.palette_buttons.append(btn)

    def end_session(self):
        self.remove_key_bindings()
        if self.stopwatch_job:
            self.after_cancel(self.stopwatch_job)
            self.stopwatch_job = None
        self.controller.frames["ResultsPage"].show_results(self.session_results, self.session_questions, self.origin_page)
        self.controller.show_frame("ResultsPage")

    def next_question(self):
        """Navigates to the next question in the session."""
        if self.session_questions and self.current_q_index < len(self.session_questions) - 1:
            self.current_q_index += 1
            self.load_question()

    def prev_question(self):
        """Navigates to the previous question in the session."""
        if self.session_questions and self.current_q_index > 0:
            self.current_q_index -= 1
            self.load_question()

    def setup_key_bindings(self):
        """Binds keyboard events to the handler function."""
        # We bind to the main controller window to capture key presses globally
        # as long as this page is active.
        self.controller.bind("<KeyPress>", self._on_key_press)
        print("DEBUG: Keyboard shortcuts activated for Mock Test.")

    def remove_key_bindings(self):
        """Unbinds keyboard events to prevent them from firing on other pages."""
        self.controller.unbind("<KeyPress>")
        print("DEBUG: Keyboard shortcuts deactivated.")

    def _select_option(self, option_index):
        """Helper function to select a radio button via keyboard."""
        # The radio button values are "0", "1", "2", "3"
        self.controller.selected_option.set(str(option_index))

    def _on_key_press(self, event):
        """The main handler for all keyboard shortcuts."""
        # event.keysym gives us the name of the key that was pressed

        # 1. Handle number keys for selecting options
        if event.keysym in ("1", "2", "3", "4"):
            # Convert "1" to index 0, "2" to index 1, etc.
            self._select_option(int(event.keysym) - 1)

        # 2. Handle the Enter/Return key to check the answer
        elif event.keysym == "Return":
            # Check if the "Check Answer" button is currently active
            if self.check_button.winfo_ismapped():
                self.check_answer()

        # 3. Handle navigation with arrow keys
        elif event.keysym == "Left":
            self.prev_question()
        elif event.keysym == "Right":
            self.next_question()

        # 4. Handle rating keys (A, G, E) after answering
        else:
            key = event.keysym.lower()
            # Check if the feedback buttons are currently active
            if self.feedback_button_frame.winfo_ismapped():
                if key == "a":
                    self.update_and_next("again")
                elif key == "g":
                    self.update_and_next("good")
                elif key == "e":
                    self.update_and_next("easy")
