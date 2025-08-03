# In file: pages/welcome_page.py

import customtkinter as ctk
import os
import random
import logging
from PIL import Image
import pywinstyles

from pages.base_page import Page
from theme import Theme
from components.custom_widgets import create_circular_image
from utils.helpers import resource_path


class WelcomePage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # --- Load and Display Background Wallpaper ---
        wallpaper_path = self.get_random_wallpaper(resource_path("assets/wallpapers"))
        if wallpaper_path:
            bg_image_pil = Image.open(wallpaper_path).resize((self.winfo_screenwidth(), self.winfo_screenheight()))
            self.bg_image_tk = ctk.CTkImage(bg_image_pil, size=(self.winfo_screenwidth(), self.winfo_screenheight()))
            bg_label = ctk.CTkLabel(self, image=self.bg_image_tk, text="")
            bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        else:
            self.configure(fg_color=("gray10", "gray10"))

        # --- Main container will be made transparent ---
        # The bg_color is the color that will be made transparent by pywinstyles
        TRANSPARENT_COLOR = '#010101'
        self.main_frame = ctk.CTkFrame(self, fg_color=TRANSPARENT_COLOR, corner_radius=20)
        self.main_frame.place(relx=0.5, rely=0.5, anchor="center")

        # --- ADD THIS NEW LABEL for the API counter ---
        api_counter_label = ctk.CTkLabel(self, textvariable=self.controller.api_count_var,
                                         font=ctk.CTkFont(**Theme.SMALL_FONT),
                                         fg_color=("gray70", "gray17"), corner_radius=5)
        api_counter_label.place(relx=0.99, rely=0.02, anchor="ne", relwidth="", relheight="")

        # Make the frame transparent using pywinstyles
        pywinstyles.set_opacity(self.main_frame, color=TRANSPARENT_COLOR)

        # --- Header Frame for Welcome Text and Profile Picture ---
        header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header_frame.pack(pady=(30, 20), padx=40)

        welcome_label = ctk.CTkLabel(header_frame, text="Welcome, Ganesh", font=ctk.CTkFont(**Theme.TITLE_FONT))
        welcome_label.pack(side="left", padx=20)

        # Check Profile Picture Path
        profile_path = resource_path("assets/images/profile.png")
        print(f"DEBUG: Profile picture path is: '{profile_path}'")
        print(f"DEBUG: Does profile picture exist? {os.path.exists(profile_path)}")

        circular_img = create_circular_image(resource_path("assets/images/profile.png"), 120)
        if circular_img:
            profile_image = ctk.CTkImage(circular_img, size=(120, 120))
            profile_label = ctk.CTkLabel(header_frame, image=profile_image, text="")
            profile_label.pack(side="left", padx=20)
        else:
            logging.warning("profile.png not found.")
            ctk.CTkFrame(header_frame, width=120, height=120, corner_radius=60, fg_color="gray20").pack(side="left",
                                                                                                        padx=20)

        ctk.CTkLabel(self.main_frame, text='"Time is spent where your priorities lie."',
                     font=ctk.CTkFont(**Theme.SUBTITLE_FONT)).pack(pady=(0, 40))
        ctk.CTkLabel(self.main_frame, text="Select a Subject", font=ctk.CTkFont(**Theme.H3_FONT)).pack()

        # --- Subject Cards Frame ---
        subject_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        subject_frame.pack(pady=Theme.CARD_PADY, padx=100, fill="x")
        subject_frame.grid_columnconfigure((0, 1), weight=1)

        subjects = {
            "Mathematics": resource_path("assets/icons/math_icon.png"),
            "English": resource_path("assets/icons/english_icon.png"),
            "Reasoning": resource_path("assets/icons/reasoning_icon.png"),
            "General Knowledge": resource_path("assets/icons/gk_icon.png")
        }

        for i, (subject, icon_path) in enumerate(subjects.items()):
            row, col = divmod(i, 2)
            try:
                icon_image = ctk.CTkImage(Image.open(icon_path), size=(26, 26))
            except FileNotFoundError:
                icon_image = None
                logging.warning(f"Icon not found: {icon_path}")

            card = ctk.CTkButton(subject_frame, text=subject, fg_color=Theme.SUBJECT_COLORS.get(subject), height=100,
                                 font=ctk.CTkFont(**Theme.H3_FONT), image=icon_image, compound="left", anchor="center",
                                 command=lambda s=subject: controller.go_to_subject_page(s))
            card.grid(row=row, column=col, padx=Theme.CARD_PADX, pady=Theme.CARD_PADY, sticky="ew")

        ctk.CTkButton(self.main_frame, text="Overall Dashboard",
                      command=lambda: controller.frames["DashboardPage"].load_data(), height=40).pack(pady=(30, 5),
                                                                                                      padx=40, fill="x")
        ctk.CTkButton(self.main_frame, text="Exit Fullscreen (Esc)", command=controller.quit, height=40,
                      fg_color=Theme.ERROR_COLOR).pack(pady=(5, 30), padx=40, fill="x")

    def get_random_wallpaper(self, folder_path):
        if not os.path.exists(folder_path):
            # Use the correct 'folder_path' variable here
            logging.warning(f"Wallpaper folder '{folder_path}' not found.")
            return None

        # Use 'folder_path' here
        wallpapers = [f for f in os.listdir(folder_path) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]

        if not wallpapers:
            # Use 'folder_path' here
            logging.warning(f"No wallpapers found in '{folder_path}'.")
            return None

        # And use 'folder_path' here
        return os.path.join(folder_path, random.choice(wallpapers))
