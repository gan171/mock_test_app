import re
import os

# This line gets the absolute path to the directory where this file is located,
# which we can use as a reliable base for our project.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# We go up one level to get the true project root (since this file is in 'utils')
PROJECT_ROOT = os.path.dirname(BASE_DIR)


def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    # Join the project root with the relative path to the asset
    return os.path.join(PROJECT_ROOT, relative_path)


def format_text(text):
    if not isinstance(text, str): return text

    # --- FIX: Added new rules for multiplication symbols ---
    text = re.sub(r'\\frac\{(.+?)\}\{(.+?)\}', r'(\1)/(\2)', text)
    text = re.sub(r'\\cdot', '·', text)
    text = re.sub(r'\\times', '×', text)

    sup_map = {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹'}

    def sup_repl(match): return "".join(sup_map.get(char, f'^{char}') for char in match.group(1))

    text = re.sub(r'<sup>(.*?)</sup>', sup_repl, text)
    text = re.sub(r'tan2(\w)', r'tan²\1', text)
    text = re.sub(r'sin2(\w)', r'sin²\1', text)
    text = re.sub(r'cos2(\w)', r'cos²\1', text)
    return text
