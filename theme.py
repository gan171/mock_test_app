import customtkinter as ctk


class Theme:
    """
    Centralizes all styling constants for the application.
    Fonts are defined as dictionaries and instantiated in the UI code.
    """

    # --- FONT DEFINITIONS (as Dictionaries) ---
    TITLE_FONT = {"size": 40, "weight": "bold"}
    SUBTITLE_FONT = {"size": 22, "slant": "italic"}
    H2_FONT = {"size": 30, "weight": "bold"}
    H3_FONT = {"size": 20, "weight": "bold"}
    BODY_FONT = {"size": 18}
    BUTTON_FONT = {"size": 16, "weight": "bold"}
    SMALL_FONT = {"size": 16}
    TEXTBOX_FONT = {"size": 16}
    ENTRY_FONT = {"size": 14}

    # --- COLOR PALETTE (Using Hex Codes for compatibility) ---
    SUBJECT_COLORS = {
        "Mathematics": "#1f77b4",
        "English": "#2ca02c",
        "Reasoning": "#ff7f0e",
        "General Knowledge": "#9467bd"
    }

    SUCCESS_COLOR = "#2E8B57"  # SeaGreen
    ERROR_COLOR = "#FF6347"  # Tomato
    NEUTRAL_COLOR = "#7F7F7F"  # Gray50
    INFO_COLOR = "#3498DB"  # A nice blue
    WARNING_COLOR = "#F1C40F"  # Yellow

    # --- PADDING & GEOMETRY ---
    MAIN_PADX = 20
    MAIN_PADY = 10

    BUTTON_PADY = 5
    CARD_PADX = 20
    CARD_PADY = 20
