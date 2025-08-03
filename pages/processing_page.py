import logging
import os
import random
import re
import threading
import time
from tkinter import filedialog, messagebox

import customtkinter as ctk
import pytesseract
from PIL import Image, ImageGrab
import shutil

from components.image_parsers import ImageParserToplevel, ManualEntryToplevel
from pages.base_page import Page
from services.question_store import QuestionStore
from theme import Theme
from utils.helpers import format_text, resource_path
import pytesseract


pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

class ProcessingPage(Page):
    MINI_BATCH_SIZE = 4
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        ctk.CTkButton(self, text="< Back", command=self.go_back).grid(row=0, column=0, padx=20, pady=10, sticky="nw")

        self.mode_frame = ctk.CTkFrame(self)
        self.mode_frame.grid(row=1, column=0, padx=20, pady=10, sticky="new")
        self.text_batch_button = ctk.CTkButton(self.mode_frame, text="Add Text Batch",
                                               command=lambda: self.start_batch_process(mode='text'))
        self.text_batch_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")

        self.visual_batch_button = ctk.CTkButton(self.mode_frame, text="Add Visual Batch",
                                                 command=lambda: self.start_batch_process(mode='visual'))
        self.visual_batch_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")
        self.manual_batch_button = ctk.CTkButton(self.mode_frame, text="Manual Entry Batch",
                                                 fg_color="purple",
                                                 command=lambda: self.start_batch_process(mode='manual'))
        self.manual_batch_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")
        self.paste_button = ctk.CTkButton(self.mode_frame, text="Paste from Clipboard", command=self.paste_image)
        self.paste_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")

        status_frame = ctk.CTkFrame(self)
        status_frame.grid(row=2, column=0, padx=20, pady=0, sticky="new")
        self.status_label = ctk.CTkLabel(status_frame, text="Select an upload method.")
        self.status_label.pack(padx=10, pady=5)
        self.batch_status_label = ctk.CTkLabel(status_frame, text="", text_color="cyan")
        self.batch_status_label.pack(padx=10, pady=5)
        self.progress_bar = ctk.CTkProgressBar(status_frame)
        self.progress_bar.set(0)
        content_frame = ctk.CTkFrame(self)
        content_frame.grid(row=3, column=0, padx=20, pady=10, sticky="nsew")
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_rowconfigure(0, weight=1)
        self.mock_test_frame = ctk.CTkScrollableFrame(content_frame, fg_color="transparent")
        self.mock_test_frame.grid(row=0, column=0, padx=20, pady=10, sticky="nsew")
        self.question_label = ctk.CTkLabel(self.mock_test_frame, text="", wraplength=750,
                                           font=ctk.CTkFont(**Theme.BODY_FONT))
        self.question_label.pack(anchor="w", padx=10, pady=(10, 20))
        self.option_widgets = []
        self.tagging_frame = ctk.CTkFrame(content_frame)
        self.tagging_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.tagging_frame.grid_remove()
        ctk.CTkLabel(self.tagging_frame, text="Topic:").grid(row=0, column=0, padx=5, pady=5)
        self.topic_entry = ctk.CTkEntry(self.tagging_frame, width=200, font=ctk.CTkFont(**Theme.ENTRY_FONT))
        self.topic_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        ctk.CTkLabel(self.tagging_frame, text="Sub-topic:").grid(row=0, column=2, padx=5, pady=5)
        self.subtopic_entry = ctk.CTkEntry(self.tagging_frame, width=200, font=ctk.CTkFont(**Theme.ENTRY_FONT))
        self.subtopic_entry.grid(row=0, column=3, padx=5, pady=5, sticky="ew")
        self.tagging_frame.grid_columnconfigure((1, 3), weight=1)
        self.bottom_frame = ctk.CTkFrame(self)
        self.bottom_frame.grid(row=4, column=0, padx=20, pady=10, sticky="sew")
        self.save_button = ctk.CTkButton(self.bottom_frame, text="Save Question", command=self.save_question,
                                         state="disabled")
        self.save_and_next_button = ctk.CTkButton(self.bottom_frame, text="Save & Next",
                                                  command=self.save_and_process_next, state="disabled",
                                                  fg_color=Theme.SUCCESS_COLOR)
        self.skip_button = ctk.CTkButton(self.bottom_frame, text="Skip", command=self.skip_question_in_batch,
                                         state="disabled", fg_color=Theme.NEUTRAL_COLOR)
        self.save_button.pack(side="right", padx=10, pady=10)
        self.save_and_next_button.pack(side="right", padx=10, pady=10)
        self.skip_button.pack(side="right", padx=10, pady=10)

    def _process_text_batch(self, text_batch, file_batch, log_file_path):
        """
        Helper function to process a 'mini-batch' of text with a single API call.
        """
        if not text_batch:
            return 0, 0, 0

        # --- THIS IS THE FIX ---
        # Each thread creates its own QuestionStore instance, which means
        # it gets its own, safe database connection.
        thread_safe_store = QuestionStore()

        saved, skipped, errors = 0, 0, 0
        prompt_text = "\n---NEXT QUESTION---\n".join(text_batch)
        extracted_results = self.ai_handler.structure_text_batch_to_questions(prompt_text)

        if extracted_results and isinstance(extracted_results, list):
            for i, data in enumerate(extracted_results):
                filepath = file_batch[i]
                data['topic'] = self.controller.current_subject

                # --- THIS IS THE FIX ---
                # 1. Create a destination for the source screenshot copy
                source_ss_dir_relative = "data/source_screenshots"
                source_ss_dir_absolute = resource_path(source_ss_dir_relative)
                os.makedirs(source_ss_dir_absolute, exist_ok=True)

                # 2. Copy the file and get the new relative path
                new_filename = f"source_{int(time.time())}_{random.randint(100, 999)}{os.path.splitext(filepath)[1]}"
                shutil.copy(filepath, os.path.join(source_ss_dir_absolute, new_filename))
                data['source_image_path'] = f"{source_ss_dir_relative}/{new_filename}".replace("\\", "/")
                # --- END OF FIX ---

                # Use the new thread-safe store for DB operations
                if thread_safe_store.check_for_duplicate(data.get("question_text", "")):
                    skipped += 1
                    continue

                success, _ = thread_safe_store.save_question(data)
                if success:
                    saved += 1
                    with open(log_file_path, "a") as f:
                        f.write(f"{filepath}\n")
                else:
                    errors += 1
        else:
            errors = len(text_batch)

        return saved, skipped, errors

    def run_manual_batch(self, filepaths):
        saved, skipped, errors = 0, 0, 0
        log_file_path = "data/processed_files.log"

        for i, filepath in enumerate(filepaths):
            self.batch_status_label.configure(
                text=f"Manual Entry {i + 1}/{len(filepaths)}: {os.path.basename(filepath)}")
            self.update_idletasks()  # Force UI update

            # Step 1: Perform OCR
            raw_text = self.perform_ocr_on_image(filepath)
            if not raw_text:
                skipped += 1
                continue

            # Step 2: Auto-parse the text
            parsed_data = self.parse_raw_text(raw_text)

            # Step 3: Open the editor window for user verification
            dialog = ManualEntryToplevel(self, image_path=filepath, raw_text=raw_text, parsed_data=parsed_data)
            final_data = dialog.get_data()

            if final_data == "STOP_BATCH":
                skipped += (len(filepaths) - i)  # Count remaining files as skipped
                break  # Exit the loop early

            if final_data:
                # Step 4: Add topic and check for duplicates BEFORE saving
                final_data['topic'] = self.controller.current_subject
                final_data['sub_topic'] = ""  # Can be edited later

                if self.question_store.check_for_duplicate(final_data["question"]):
                    if messagebox.askyesno("Duplicate Found", "This question appears to already exist. Save anyway?",
                                           parent=self):
                        pass  # Continue to saving
                    else:
                        skipped += 1
                        continue  # Skip this question

                # Step 5: Save the verified data
                success, _ = self.question_store.save_question(final_data)
                if success:
                    saved += 1
                    with open(log_file_path, "a") as f:
                        f.write(f"{filepath}\n")
                else:
                    errors += 1
            else:
                skipped += 1  # User closed the dialog without saving

        summary_message = f"Manual Batch Finished!\n\n- Questions Saved: {saved}\n- Skipped: {skipped}\n- Errors: {errors}"
        messagebox.showinfo("Complete", summary_message)
        self.go_back()

    def perform_ocr_on_image(self, image_path):
        """Uses Tesseract to extract raw text from an image file."""
        try:
            # This method will now work correctly
            image = Image.open(image_path)
            image = image.convert('L')
            text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            logging.error(f"Error during OCR processing: {e}")
            return None

    # Add this new method to the ProcessingPage class
    def run_visual_batch_processing(self, filepaths):
        saved, skipped, errors = 0, 0, 0
        log_file_path = resource_path("data/processed_files.log")

        for i, filepath in enumerate(filepaths):
            self.batch_status_label.configure(
                text=f"Parsing image {i + 1}/{len(filepaths)}: {os.path.basename(filepath)}")

            parser_dialog = ImageParserToplevel(self, image_path=filepath)
            parsed_data = parser_dialog.get_data()

            if parsed_data and parsed_data["correct_index"] != -1:
                try:
                    # --- THIS IS THE FIX ---
                    # We will now construct and save RELATIVE paths to the database

                    # Define the relative folder path
                    image_folder_relative = os.path.join("data", "question_images")
                    # Get the absolute path for saving the file
                    image_folder_absolute = resource_path(image_folder_relative)
                    os.makedirs(image_folder_absolute, exist_ok=True)

                    # Save question image and store its RELATIVE path
                    q_filename = f"q_img_{int(time.time())}_{random.randint(100, 999)}.png"
                    q_path_absolute = os.path.join(image_folder_absolute, q_filename)
                    q_path_relative = os.path.join(image_folder_relative, q_filename).replace("\\", "/")
                    parsed_data["question_crop"].save(q_path_absolute)

                    # Save option images and store their RELATIVE paths
                    option_paths = []
                    for j, opt_crop in enumerate(parsed_data["option_crops"]):
                        opt_filename = f"opt_img_{int(time.time())}_{j}.png"
                        opt_path_absolute = os.path.join(image_folder_absolute, opt_filename)
                        opt_path_relative = os.path.join(image_folder_relative, opt_filename).replace("\\", "/")
                        opt_crop.save(opt_path_absolute)
                        option_paths.append({"image_path": opt_path_relative})

                    final_data = {
                        "question_text": "",
                        "question_image_path": q_path_relative,  # Save relative path
                        "options_are_visual": True,
                        "options": option_paths,  # Contains relative paths
                        "correct_answer_index": parsed_data["correct_index"],
                        "topic": self.controller.current_subject,
                        "sub_topic": ""
                    }

                    success, _ = self.question_store.save_question(final_data)
                    if success:
                        saved += 1
                        with open(log_file_path, "a") as f:
                            f.write(f"{filepath}\n")

                except Exception as e:
                    logging.error(f"Error saving parsed visual question {os.path.basename(filepath)}: {e}")
                    errors += 1
            else:
                skipped += 1

        messagebox.showinfo("Visual Batch Complete",
                            f"Finished!\n\n- Saved: {saved}\n- Skipped: {skipped}\n- Errors: {errors}")
        self.go_back()



    def go_back(self):
        self.clear_ui()
        if self.controller.current_subject:
            self.controller.go_to_subject_page(self.controller.current_subject)
        else:
            self.controller.show_frame("WelcomePage")

    def confirm_api_call(self, msg):
        return messagebox.askyesno("Confirm API Usage", f"{msg}\n\nThis may incur costs. Proceed?")

    # In the ProcessingPage class

    def start_batch_process(self, mode):
        folder_path = filedialog.askdirectory(title=f"Select Folder for {mode.capitalize()} Batch")
        if not folder_path: return

        # --- NEW: Read the processed files log ---
        log_file_path = "data/processed_files.log"
        processed_files = set()
        try:
            os.makedirs("data", exist_ok=True)
            with open(log_file_path, "r") as f:
                # We use .strip() to remove any newline characters
                processed_files = set(line.strip() for line in f)
        except FileNotFoundError:
            # It's okay if the file doesn't exist yet
            pass

        # Get all image paths from the folder
        all_filepaths = [os.path.join(folder_path, f) for f in os.listdir(folder_path) if
                         f.lower().endswith(('.png', '.jpg', '.jpeg'))]

        # --- NEW: Filter out files that are already in the log ---
        filepaths_to_process = [fp for fp in all_filepaths if fp not in processed_files]

        if not filepaths_to_process:
            messagebox.showinfo("All Done", "All images in this folder have already been processed successfully.")
            return

        if not messagebox.askyesno("Confirm",
                                   f"{len(filepaths_to_process)} new or unprocessed images found.\n\nProcess these images in '{mode}' mode?"):
            return

        self.controller.current_batch_index = 0

        if mode == 'manual':
            # Don't use a thread for manual mode as it's interactive
            self.run_manual_batch(filepaths_to_process)
        elif mode == 'visual':
            self.visual_batch_files = filepaths_to_process
            self.visual_batch_index = 0
            self.process_next_visual_image()
        else:  # mode == 'text'
            self.progress_bar.pack(pady=5, padx=10, fill="x")
            self.progress_bar.set(0)
            self.batch_status_label.configure(text="Calculating ETA...")
            self.controller.batch_files = filepaths_to_process
            threading.Thread(target=self.run_automatic_batch, daemon=True).start()

        # In file: pages/processing_page.py
        # Inside the ProcessingPage class

    def process_next_visual_image(self):
        """Processes one image from the visual batch queue, then schedules the next."""
        # Check if we have processed all files
        if self.visual_batch_index >= len(self.visual_batch_files):
            messagebox.showinfo("Visual Batch Complete", f"Finished processing {self.visual_batch_index} images.")
            self.go_back()
            return

        # Get the current file
        filepath = self.visual_batch_files[self.visual_batch_index]
        self.batch_status_label.configure(
            text=f"Parsing image {self.visual_batch_index + 1}/{len(self.visual_batch_files)}: {os.path.basename(filepath)}")

        # This now runs safely on the main thread
        parser_dialog = ImageParserToplevel(self, image_path=filepath)
        parsed_data = parser_dialog.get_data()  # This call waits until the user is done

        if parsed_data and parsed_data["correct_index"] != -1:
            try:
                # Save the cropped images and create the JSON data
                image_folder = resource_path("data/question_images")
                os.makedirs(image_folder, exist_ok=True)

                q_filename = f"q_img_{int(time.time())}_{random.randint(100, 999)}.png"
                q_path = os.path.join(image_folder, q_filename)
                parsed_data["question_crop"].save(q_path)

                option_paths = []
                for j, opt_crop in enumerate(parsed_data["option_crops"]):
                    opt_filename = f"opt_img_{int(time.time())}_{j}.png"
                    opt_path = os.path.join(image_folder, opt_filename)
                    opt_crop.save(opt_path)
                    option_paths.append({"image_path": opt_path})

                final_data = {
                    "question_text": "",  # Visual questions have no primary text
                    "question_image_path": q_path,
                    "options_are_visual": True,
                    "options": option_paths,
                    "correct_answer_index": parsed_data["correct_index"],
                    "topic": self.controller.current_subject,
                    "sub_topic": ""  # Sub-topic can be added later in Review page
                }

                # Use the original filepath for the log
                log_file_path = resource_path("data/processed_files.log")
                success, _ = self.question_store.save_question(final_data)
                if success:
                    with open(log_file_path, "a") as f:
                        f.write(f"{filepath}\n")

            except Exception as e:
                logging.error(f"Error saving parsed visual question {os.path.basename(filepath)}: {e}")

        # Move to the next image
        self.visual_batch_index += 1

        # Schedule the next iteration of the loop
        self.after(50, self.process_next_visual_image)

    def run_automatic_batch(self):
        total_saved, total_skipped, total_errors = 0, 0, 0
        total_files = len(self.controller.batch_files)
        start_time = time.time()
        log_file_path = "data/processed_files.log"

        mini_batch_text = []
        mini_batch_files = []

        for i, filepath in enumerate(self.controller.batch_files):
            # --- UI Update and ETA Calculation ---
            progress_val = (i + 1) / total_files
            elapsed_time = time.time() - start_time
            time_per_item = elapsed_time / (i + 1) if i > 0 else 5
            eta_seconds = (total_files - (i + 1)) * time_per_item
            eta_str = time.strftime("%M:%S", time.gmtime(eta_seconds))
            status_text = f"Processing {i + 1}/{total_files} | ETA: {eta_str}"
            self.after(0, self.batch_status_label.configure, {"text": status_text})
            self.after(0, self.progress_bar.set, progress_val)

            # --- Collect items for the mini-batch ---
            raw_text = self.perform_ocr_on_image(filepath)
            if raw_text and len(raw_text) > 20:
                mini_batch_text.append(raw_text)
                mini_batch_files.append(filepath)

            # --- Process the mini-batch when it's full OR it's the last file ---
            if len(mini_batch_text) >= self.MINI_BATCH_SIZE or (i == total_files - 1 and mini_batch_text):
                self.after(0, self.batch_status_label.configure,
                           {"text": f"Sending batch of {len(mini_batch_text)} to AI..."})

                saved, skipped, errors = self._process_text_batch(mini_batch_text, mini_batch_files, log_file_path)

                total_saved += saved
                total_skipped += skipped
                total_errors += errors

                # Clear the mini-batch for the next set of questions
                mini_batch_text = []
                mini_batch_files = []

                # Respect rate limit between batch API calls
                time.sleep(4.1)

        # --- Final Summary ---
        summary_message = f"Batch Process Finished!\n\n- Questions Saved: {total_saved}\n- Duplicates/Skipped: {total_skipped}\n- Errors: {total_errors}"
        self.after(0, lambda: messagebox.showinfo("Automatic Batch Complete", summary_message))
        self.after(0, self.go_back)

    def process_next_in_batch(self):
        if self.controller.current_batch_index >= len(self.controller.batch_files): messagebox.showinfo(
            "Batch Complete", "All images processed."); self.go_back(); return
        self.clear_ui(keep_topic=True)
        filepath = self.controller.batch_files[self.controller.current_batch_index]
        self.batch_status_label.configure(
            text=f"Processing {self.controller.current_batch_index + 1}/{len(self.controller.batch_files)}: {os.path.basename(filepath)}")
        try:
            self.extract_text_from_image(Image.open(filepath), is_batch=True)
        except Exception as e:
            messagebox.showerror("Error",
                                 f"Error processing {os.path.basename(filepath)}: {e}\nSkipping.")
            self.skip_question_in_batch()

    def skip_question_in_batch(self):
        self.controller.current_batch_index += 1
        self.process_next_in_batch()

    def upload_image(self):
        """Processes a single image chosen from a file dialog."""
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
        if path:
            self.process_single_image(Image.open(path))

    def paste_image(self):
        """Processes a single image from the system clipboard."""
        try:
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                self.process_single_image(img)
            else:
                messagebox.showerror("Error", "No valid image on clipboard.")
        except Exception as e:
            messagebox.showerror("Error", f"Paste Error: {e}")
            logging.error(f"Paste Error: {e}")

    def process_single_image(self, image_obj):
        """
        A unified function to process a single image using the Tesseract -> AI workflow.
        This replaces the old extract_text_from_image method.
        """
        self.status_label.configure(text="Step 1: Reading text with Tesseract...", text_color="orange")
        self.update_idletasks()

        # We need to save the image temporarily to send its path to Tesseract
        temp_path = "temp_image.png"
        image_obj.save(temp_path)

        raw_text = self.perform_ocr_on_image(temp_path)

        if not raw_text or len(raw_text) < 20:
            messagebox.showerror("OCR Error", "Could not read sufficient text from the image.")
            self.status_label.configure(text="Ready.", text_color="gray")
            return

        self.status_label.configure(text="Step 2: Structuring with AI...", text_color="cyan")
        self.update_idletasks()

        extracted_data = self.ai_handler.structure_text_to_question(raw_text)

        if extracted_data:
            self.display_for_saving(is_batch=False)
        else:
            self.status_label.configure(text="AI failed to structure the text.", text_color="tomato")

    def save_and_process_next(self):
        if self.save_question(is_batch=True): self.controller.current_batch_index += 1; self.process_next_in_batch()

    def save_question(self, is_batch=False):
        correct_answer = self.controller.selected_option.get()
        if not correct_answer.isdigit(): messagebox.showerror("Error", "Select correct answer."); return False
        question_text = self.question_label.cget("text")
        duplicate = self.question_store.check_for_duplicate(question_text)
        if duplicate and not messagebox.askyesno("Duplicate",
                                                 f"Question exists in '{duplicate}'. Save anyway?"): return False
        save_data = self.controller.extracted_data
        save_data.update(
            {"question": question_text, "correct_answer_index": int(correct_answer), "topic": self.topic_entry.get(),
             "sub_topic": self.subtopic_entry.get()})
        success, _ = self.question_store.save_question(save_data)
        if success and not is_batch: messagebox.showinfo("Success", "Question saved!"); self.go_back()
        return success

    # In the ProcessingPage class
        # In file: pages/processing_page.py
        # Inside the ProcessingPage class

    def prepare_for_add(self, subject, is_batch=False):
        """Prepares the page for adding a new question, with conditional UI."""
        self.clear_ui()
        self.controller.current_subject = subject

        # This makes sure the frame containing the buttons is visible
        self.mode_frame.grid()

        # --- THIS IS THE FIX ---
        # Check the current subject and decide whether to show the visual batch button.

        if subject in ["English", "General Knowledge"]:
            # For these subjects, hide the visual batch button
            self.visual_batch_button.pack_forget()
        else:
            # For all other subjects (Maths, Reasoning), make sure it's visible
            # We pack it again to ensure it's in the correct order
            self.visual_batch_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")

        self.status_label.configure(text=f"Select an upload method for {subject or 'any topic'}.")

    def display_for_saving(self, is_batch):
        self.display_mock_test_ui(self.controller.extracted_data)
        self.tagging_frame.grid()
        for widget in self.option_widgets: widget.configure(state="normal")
        self.save_button.pack_forget()
        self.save_and_next_button.pack_forget()
        self.skip_button.pack_forget()
        if is_batch:
            self.save_and_next_button.pack(side="right", padx=10, pady=10)
            self.skip_button.pack(side="right", padx=10,
                                  pady=10)
            self.save_and_next_button.configure(
                state="normal")
            self.skip_button.configure(state="normal")
        else:
            self.save_button.pack(side="right", padx=10, pady=10)
            self.save_button.configure(state="normal")
        self.status_label.configure(text="AI complete. Review and Save.", text_color="green")

    def display_mock_test_ui(self, data):
        self.clear_ui(keep_topic=True)
        self.question_label.configure(text=format_text(data.get("question", "N/A")))
        options = data.get("options", [])
        self.controller.selected_option = ctk.StringVar(value=str(data.get("correct_answer_index", 0)))
        self.option_widgets = []
        for i, option_text in enumerate(options):
            rb = ctk.CTkRadioButton(self.mock_test_frame, text=format_text(option_text),
                                    variable=self.controller.selected_option, value=str(i),
                                    font=ctk.CTkFont(**Theme.ENTRY_FONT))
            rb.pack(anchor="w", padx=20, pady=5)
            self.option_widgets.append(rb)
        topic = data.get("topic", "")
        if self.controller.current_subject: topic = self.controller.current_subject
        self.topic_entry.delete(0, "end")
        self.topic_entry.insert(0, topic)
        self.subtopic_entry.delete(0, "end")
        self.subtopic_entry.insert(0, data.get("sub_topic", ""))

    def clear_ui(self, keep_topic=False):
        self.question_label.configure(text="")
        self.batch_status_label.configure(text="")
        self.status_label.configure(text="Select a mode.")
        self.save_button.configure(state="disabled")
        self.save_and_next_button.configure(state="disabled")
        self.skip_button.configure(state="disabled")
        self.save_button.pack_forget()
        self.save_and_next_button.pack_forget()
        self.skip_button.pack_forget()
        self.tagging_frame.grid_remove()
        self.progress_bar.pack_forget()
        if not keep_topic: self.topic_entry.delete(0, 'end')
        self.subtopic_entry.delete(0, 'end')
        for widget in getattr(self, 'option_widgets', []): widget.destroy()
        self.option_widgets = []

    def go_back(self):
        self.clear_ui()
        if self.controller.current_subject:
            self.controller.go_to_subject_page(self.controller.current_subject)
        else:
            self.controller.show_frame("WelcomePage")

    def confirm_api_call(self, msg):
        return messagebox.askyesno("Confirm API Usage", f"{msg}\n\nThis may incur costs. Proceed?")




    def process_next_in_batch(self):
        if self.controller.current_batch_index >= len(self.controller.batch_files): messagebox.showinfo(
            "Batch Complete", "All images processed."); self.go_back(); return
        self.clear_ui(keep_topic=True)
        filepath = self.controller.batch_files[self.controller.current_batch_index]
        self.batch_status_label.configure(
            text=f"Processing {self.controller.current_batch_index + 1}/{len(self.controller.batch_files)}: {os.path.basename(filepath)}")
        try:
            self.extract_text_from_image(Image.open(filepath), is_batch=True)
        except Exception as e:
            messagebox.showerror("Error",
                                 f"Error processing {os.path.basename(filepath)}: {e}\nSkipping.")
            self.skip_question_in_batch()

    def skip_question_in_batch(self):
        self.controller.current_batch_index += 1
        self.process_next_in_batch()

    def upload_image(self):
        path = filedialog.askopenfilename(filetypes=[("Images", "*.png;*.jpg;*.jpeg")])
        if path and self.confirm_api_call("Process this image?"): self.extract_text_from_image(Image.open(path),
                                                                                               is_batch=False)

    def paste_image(self):
        if not self.confirm_api_call("Process from clipboard?"): return
        try:
            img = ImageGrab.grabclipboard()
            if isinstance(img, Image.Image):
                self.extract_text_from_image(img, is_batch=False)
            else:
                messagebox.showerror("Error", "No valid image on clipboard.")
        except Exception as e:
            messagebox.showerror("Error", f"Paste Error: {e}")
            logging.error(f"Paste Error: {e}")

    def extract_text_from_image(self, image_obj, is_batch):
        self.status_label.configure(text="Processing with AI...", text_color="orange")
        self.update_idletasks()
        self.clear_ui(keep_topic=True)
        self.controller.extracted_data = self.ai_handler.extract_question_from_image(image_obj)
        if self.controller.extracted_data:
            self.display_for_saving(is_batch)
        else:
            if is_batch: self.skip_question_in_batch()

    def save_and_process_next(self):
        if self.save_question(is_batch=True): self.controller.current_batch_index += 1; self.process_next_in_batch()

    def save_question(self, is_batch=False):
        correct_answer = self.controller.selected_option.get()
        if not correct_answer.isdigit(): messagebox.showerror("Error", "Select correct answer."); return False
        question_text = self.question_label.cget("text")
        duplicate = self.question_store.check_for_duplicate(question_text)
        if duplicate and not messagebox.askyesno("Duplicate",
                                                 f"Question exists in '{duplicate}'. Save anyway?"): return False
        save_data = self.controller.extracted_data
        save_data.update(
            {"question": question_text, "correct_answer_index": int(correct_answer), "topic": self.topic_entry.get(),
             "sub_topic": self.subtopic_entry.get()})
        success, _ = self.question_store.save_question(save_data)
        if success and not is_batch: messagebox.showinfo("Success", "Question saved!"); self.go_back()
        return success

    # In the ProcessingPage class

    def prepare_for_add(self, subject, is_batch=False):
        self.clear_ui()
        self.controller.current_subject = subject

        if is_batch:
            self.mode_frame.grid_remove()  # Hide all buttons if in a batch
        else:
            self.mode_frame.grid()  # Show the frame
            # Make sure all buttons are visible for a new session
            self.text_batch_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")
            self.visual_batch_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")
            self.paste_button.pack(side="left", padx=10, pady=10, expand=True, fill="x")

            self.status_label.configure(text=f"Select an upload method for {subject or 'any topic'}.")

    def display_for_saving(self, is_batch):
        self.display_mock_test_ui(self.controller.extracted_data)
        self.tagging_frame.grid()
        for widget in self.option_widgets: widget.configure(state="normal")
        self.save_button.pack_forget()
        self.save_and_next_button.pack_forget()
        self.skip_button.pack_forget()
        if is_batch:
            self.save_and_next_button.pack(side="right", padx=10, pady=10)
            self.skip_button.pack(side="right", padx=10,
                                  pady=10)
            self.save_and_next_button.configure(
                state="normal")
            self.skip_button.configure(state="normal")
        else:
            self.save_button.pack(side="right", padx=10, pady=10)
            self.save_button.configure(state="normal")
        self.status_label.configure(text="AI complete. Review and Save.", text_color="green")

    def display_mock_test_ui(self, data):
        self.clear_ui(keep_topic=True)
        self.question_label.configure(text=format_text(data.get("question", "N/A")))
        options = data.get("options", [])
        self.controller.selected_option = ctk.StringVar(value=str(data.get("correct_answer_index", 0)))
        self.option_widgets = []
        for i, option_text in enumerate(options):
            rb = ctk.CTkRadioButton(self.mock_test_frame, text=format_text(option_text),
                                    variable=self.controller.selected_option, value=str(i),
                                    font=ctk.CTkFont(**Theme.ENTRY_FONT))
            rb.pack(anchor="w", padx=20, pady=5)
            self.option_widgets.append(rb)
        topic = data.get("topic", "")
        if self.controller.current_subject: topic = self.controller.current_subject
        self.topic_entry.delete(0, "end")
        self.topic_entry.insert(0, topic)
        self.subtopic_entry.delete(0, "end")
        self.subtopic_entry.insert(0, data.get("sub_topic", ""))

    def parse_raw_text(self, raw_text):
        """
        Uses rule-based parsing to separate question text from options.
        Returns a dictionary with 'question' and 'options'.
        """
        question_lines = []
        options = []

        # Regex to find lines that start with a number/letter and a dot/parenthesis
        # e.g., "1.", "A)", " (b) "
        option_pattern = re.compile(r'^\s*\(?([A-Da-d]|\d{1,2})\)?[.\s]\s*')

        lines = raw_text.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Check if the line matches our option pattern
            if option_pattern.match(line):
                # It's an option. Strip the prefix (e.g., "1. ") and save the rest.
                option_text = option_pattern.sub('', line).strip()
                options.append(option_text)
            else:
                # It's part of the question.
                question_lines.append(line)

        # Join the question lines back together
        question = "\n".join(question_lines)
        return {"question": question, "options": options[:4]}  # Return max 4 options

    def clear_ui(self, keep_topic=False):
        self.question_label.configure(text="")
        self.batch_status_label.configure(text="")
        self.status_label.configure(text="Select a mode.")
        self.save_button.configure(state="disabled")
        self.save_and_next_button.configure(state="disabled")
        self.skip_button.configure(state="disabled")
        self.save_button.pack_forget()
        self.save_and_next_button.pack_forget()
        self.skip_button.pack_forget()
        self.tagging_frame.grid_remove()
        self.progress_bar.pack_forget()
        if not keep_topic: self.topic_entry.delete(0, 'end')
        self.subtopic_entry.delete(0, 'end')
        for widget in getattr(self, 'option_widgets', []): widget.destroy()
        self.option_widgets = []
