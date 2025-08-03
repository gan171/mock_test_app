# In file: components/image_parsers.py

import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
from PIL import Image, ImageTk
from utils.helpers import resource_path


class ImageParserToplevel(ctk.CTkToplevel):
    def __init__(self, parent, image_path):
        super().__init__(parent)
        self.title("Image Parser Tool")
        self.transient(parent)
        self.grab_set()

        self.original_image_pil = Image.open(image_path)
        self.scale_factor = 1.0

        # --- SCALING LOGIC ---
        panel_width = 200
        padding = 80
        max_w = self.winfo_screenwidth() - panel_width - padding
        max_h = self.winfo_screenheight() - padding
        img_w, img_h = self.original_image_pil.size
        if img_w > max_w or img_h > max_h:
            self.scale_factor = min(max_w / img_w, max_h / img_h)

        display_w = int(img_w * self.scale_factor)
        display_h = int(img_h * self.scale_factor)
        self.display_image_pil = self.original_image_pil.resize((display_w, display_h), Image.Resampling.LANCZOS)
        self.display_image_tk = ImageTk.PhotoImage(self.display_image_pil)

        self.geometry(f"{display_w + panel_width + 40}x{display_h + 80}")
        self.resizable(False, False)

        # --- Data to be returned ---
        self.parsed_data = {"question_crop": None, "option_crops": [], "correct_index": -1}
        self.current_step = 0
        self.steps = [
            "Click and drag to select the QUESTION area", "Select Option 1", "Select Option 2",
            "Select Option 3", "Select Option 4", "Click on the CORRECT option's preview"
        ]

        # --- Main Layout ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.instruction_label = ctk.CTkLabel(self, text=self.steps[self.current_step],
                                              font=ctk.CTkFont(size=16, weight="bold"))
        self.instruction_label.grid(row=0, column=0, columnspan=2, pady=10)

        self.canvas = tk.Canvas(self, width=display_w, height=display_h, cursor="cross")
        self.canvas.grid(row=1, column=0, padx=10, pady=10)
        self.canvas.create_image(0, 0, anchor="nw", image=self.display_image_tk)
        self.canvas.image = self.display_image_tk

        self.rect = None
        self.start_x, self.start_y, self.current_crop_box = None, None, None

        self.canvas.bind("<ButtonPress-1>", self.on_button_press)
        self.canvas.bind("<B1-Motion>", self.on_move_press)
        self.canvas.bind("<ButtonRelease-1>", self.on_button_release)

        self.right_panel = ctk.CTkFrame(self, width=panel_width)
        self.right_panel.grid(row=1, column=1, padx=10, pady=10, sticky="ns")
        self.right_panel.pack_propagate(False)

        self.previews_frame = ctk.CTkScrollableFrame(self.right_panel, label_text="Selections")
        self.previews_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.preview_labels = []

        self.confirm_button = ctk.CTkButton(self.right_panel, text="Confirm Selection", command=self.confirm_selection,
                                            state="disabled")
        self.confirm_button.pack(side="bottom", fill="x", padx=5, pady=5)

        self.save_button = ctk.CTkButton(self.right_panel, text="Save & Finish", command=self.save_and_finish,
                                         state="disabled", fg_color="green")
        self.save_button.pack(side="bottom", fill="x", padx=5, pady=5)

    def on_button_press(self, event):
        if self.current_step < 5:
            self.start_x = self.canvas.canvasx(event.x)
            self.start_y = self.canvas.canvasy(event.y)
            if self.rect: self.canvas.delete(self.rect)
            self.rect = self.canvas.create_rectangle(self.start_x, self.start_y, self.start_x, self.start_y,
                                                     outline='red', width=2, dash=(4, 2))

    def on_move_press(self, event):
        if self.start_x is None or self.current_step >= 5: return
        cur_x, cur_y = (self.canvas.canvasx(event.x), self.canvas.canvasy(event.y))
        self.canvas.coords(self.rect, self.start_x, self.start_y, cur_x, cur_y)

    def on_button_release(self, event):
        if self.start_x is None or self.current_step >= 5: return
        end_x, end_y = (self.canvas.canvasx(event.x), self.canvas.canvasy(event.y))
        self.current_crop_box = (
            min(self.start_x, end_x), min(self.start_y, end_y), max(self.start_x, end_x), max(self.start_y, end_y))
        self.start_x, self.start_y = None, None
        self.confirm_button.configure(state="normal")

    def confirm_selection(self):
        if not self.current_crop_box: return

        scaled_coords = [int(c / self.scale_factor) for c in self.current_crop_box]

        crop_coords = [int(c) for c in scaled_coords]  # Ensure they are integers
        crop_coords[0] = max(0, crop_coords[0])
        crop_coords[1] = max(0, crop_coords[1])
        crop_coords[2] = min(self.original_image_pil.width, crop_coords[2])
        crop_coords[3] = min(self.original_image_pil.height, crop_coords[3])

        cropped_pil = self.original_image_pil.crop(crop_coords)

        preview_img = ctk.CTkImage(cropped_pil, size=self.get_preview_size(cropped_pil))
        preview_label = ctk.CTkLabel(self.previews_frame, image=preview_img, text="")
        preview_label.pack(pady=5)
        self.preview_labels.append(preview_label)

        if self.current_step == 0:
            self.parsed_data["question_crop"] = cropped_pil
        else:
            self.parsed_data["option_crops"].append(cropped_pil)
            option_index = len(self.parsed_data["option_crops"]) - 1
            preview_label.bind("<Button-1>", lambda e, idx=option_index: self.select_correct_answer(idx))

        self.current_step += 1
        self.update_ui_for_step()

    def select_correct_answer(self, index):
        if self.current_step != 5: return

        for i, label in enumerate(self.preview_labels[1:]):
            border_color = "green" if i == index else "transparent"
            label.configure(fg_color=border_color)

        self.parsed_data["correct_index"] = index
        self.save_button.configure(state="normal")
        self.instruction_label.configure(text="Correct answer selected! Click 'Save & Finish'")

    def update_ui_for_step(self):
        self.instruction_label.configure(text=self.steps[self.current_step])
        self.confirm_button.configure(state="disabled")
        self.canvas.delete(self.rect)
        self.rect, self.current_crop_box = None, None

        if self.current_step >= 5:
            self.confirm_button.pack_forget()
            self.canvas.configure(cursor="arrow")
            if self.parsed_data["correct_index"] == -1:
                self.save_button.configure(state="disabled")

    def get_preview_size(self, pil_image):
        w, h = pil_image.size
        max_w = 150
        if w > max_w:
            ratio = max_w / w
            return (max_w, int(h * ratio))
        return (w, h)

    def save_and_finish(self):
        if self.parsed_data["correct_index"] == -1:
            messagebox.showerror("Error", "Please select the correct answer before saving.")
            return
        self.grab_release()
        self.destroy()

    def get_data(self):
        self.master.wait_window(self)
        return self.parsed_data


class ManualEntryToplevel(ctk.CTkToplevel):
    def __init__(self, parent, image_path, raw_text, parsed_data):
        super().__init__(parent)
        self.title("Manual Entry & Verification")

        # --- FIX 1: Make window fullscreen ---
        self.attributes('-fullscreen', True)

        self.transient(parent)
        self.grab_set()

        # result can be the data dict, or a string like "STOP"
        self.result = None

        # --- Main Layout: 2 columns (Editor, Image) ---
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- LEFT PANEL: The Editor ---
        editor_frame = ctk.CTkFrame(self)
        editor_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        editor_frame.grid_rowconfigure(1, weight=1)  # Allow scrollable area to expand
        editor_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(editor_frame, text="Verify & Correct the Data", font=ctk.CTkFont(size=16, weight="bold")).grid(
            row=0, column=0, pady=10)

        # Main editor fields in a scrollable frame
        editor_fields_frame = ctk.CTkScrollableFrame(editor_frame, label_text="Parsed Data")
        editor_fields_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        editor_fields_frame.grid_columnconfigure(0, weight=1)

        # Raw Text Box (for reference and copy-pasting)
        ctk.CTkLabel(editor_fields_frame, text="Raw OCR Text (for reference)").pack(anchor="w", padx=10)
        raw_text_box = ctk.CTkTextbox(editor_fields_frame, height=120)
        raw_text_box.pack(fill="x", expand=True, padx=10, pady=5)
        raw_text_box.insert("1.0", raw_text)

        # Question field
        ctk.CTkLabel(editor_fields_frame, text="Question").pack(anchor="w", padx=10, pady=(10, 0))
        self.question_entry = ctk.CTkTextbox(editor_fields_frame, height=120)
        self.question_entry.pack(fill="x", expand=True, padx=10, pady=5)
        self.question_entry.insert("1.0", parsed_data.get("question", ""))

        # --- FIX 2: Ensure all 4 options are visible ---
        # Option fields
        self.option_entries = []
        for i in range(4):
            ctk.CTkLabel(editor_fields_frame, text=f"Option {i + 1}").pack(anchor="w", padx=10, pady=(5, 0))
            entry = ctk.CTkEntry(editor_fields_frame)
            entry.pack(fill="x", expand=True, padx=10, pady=2)
            if i < len(parsed_data.get("options", [])):
                entry.insert(0, parsed_data["options"][i])
            self.option_entries.append(entry)

        # Correct Answer selection
        ctk.CTkLabel(editor_fields_frame, text="Correct Answer").pack(anchor="w", padx=10, pady=(10, 0))
        self.correct_answer_var = ctk.StringVar(value="-1")
        radio_frame = ctk.CTkFrame(editor_fields_frame, fg_color="transparent")
        radio_frame.pack(fill="x", padx=10, pady=5)
        for i in range(4):
            ctk.CTkRadioButton(radio_frame, text=f"{i + 1}", variable=self.correct_answer_var, value=str(i)).pack(
                side="left", padx=10, expand=True)

        # --- FIX 3: Add buttons to Save or End Batch ---
        button_frame = ctk.CTkFrame(editor_frame, fg_color="transparent")
        button_frame.grid(row=2, column=0, padx=10, pady=10, sticky="ew")
        button_frame.grid_columnconfigure((0, 1), weight=1)

        self.end_button = ctk.CTkButton(button_frame, text="End Batch Early", command=self.end_batch, height=40,
                                        fg_color="tomato")
        self.end_button.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.save_button = ctk.CTkButton(button_frame, text="Save & Next", command=self.save_and_close, height=40,
                                         fg_color="green")
        self.save_button.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # --- RIGHT PANEL: The Image ---
        image_frame = ctk.CTkFrame(self)
        image_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        image_frame.grid_rowconfigure(0, weight=1)
        image_frame.grid_columnconfigure(0, weight=1)

        image_pil = Image.open(image_path)

        # --- THIS IS THE FIX FOR THE ZOOMED IMAGE ---
        # Define a maximum width for the image panel and resize the image to fit.
        max_image_width = 600
        if image_pil.width > max_image_width:
            ratio = max_image_width / image_pil.width
            new_height = int(image_pil.height * ratio)
            image_pil = image_pil.resize((max_image_width, new_height), Image.Resampling.LANCZOS)
        # --- END OF FIX ---

        image_tk = ctk.CTkImage(image_pil, size=image_pil.size)

        img_scroll_frame = ctk.CTkScrollableFrame(image_frame, label_text="Reference Screenshot")
        img_scroll_frame.grid(row=0, column=0, sticky="nsew")

        image_label = ctk.CTkLabel(img_scroll_frame, image=image_tk, text="")
        image_label.pack(padx=10, pady=10)

    def save_and_close(self):
        if self.correct_answer_var.get() == "-1":
            messagebox.showerror("Selection Missing", "Please select the correct answer.", parent=self)
            return

        # This dictionary is the final question data
        self.result = {
            "question": self.question_entry.get("1.0", "end-1c").strip(),
            "options": [entry.get().strip() for entry in self.option_entries],
            "correct_answer_index": int(self.correct_answer_var.get())
        }
        self.grab_release()
        self.destroy()

    def end_batch(self):
        # Set a special result to signal the loop to stop
        self.result = "STOP_BATCH"
        self.grab_release()
        self.destroy()

    def get_data(self):
        self.master.wait_window(self)
        return self.result
