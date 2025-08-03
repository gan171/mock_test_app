# In file: pages/base_page.py

import customtkinter as ctk

class Page(ctk.CTkFrame):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent)
        self.controller = controller
        for key, value in kwargs.items():
            setattr(self, key, value)
