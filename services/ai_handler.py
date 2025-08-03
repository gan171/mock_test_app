import google.generativeai as genai
import re
import json
from tkinter import messagebox
import logging  # Import logging


class AIHandler:
    """
    Handles all interactions with the Gemini AI model, including
    extracting questions and generating explanations.
    """

    def __init__(self, controller):
        self.model = None
        self.controller = controller

    def configure_model(self, model):
        """Sets the generative model to be used for API calls."""
        self.model = model

    def extract_question_from_image(self, image_obj):
        """
        Takes a PIL Image object, sends it to the Gemini API, and returns
        a structured dictionary of the question data.
        """
        print("--- WARNING: The OLD, expensive image-based AI function was called! ---")
        if not self.model:
            messagebox.showerror("AI Error", "Gemini model is not configured.")
            return None

        raw_text = ""
        try:
            prompt = """Analyze the image from a competitive exam screenshot (like SSC CGL). You must return ONLY a valid JSON object with the following keys: "question": The full question text. "options": A list of the 4 option texts. "topic": The main subject. Must be one of: "Mathematics", "English", "Reasoning", or "General Knowledge". "sub_topic": A specific sub-topic. "correct_answer_index": The 0-based index of the correct answer, identified from visual cues (green highlight, checkmark). Default to 0 if unsure."""

            response = self.model.generate_content([prompt, image_obj])
            raw_text = response.text

            json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(0)
                return json.loads(json_text)
            else:
                raise ValueError("No valid JSON object found in the AI's response.")

        except Exception as e:
            # Use logger and still show a user-friendly message
            logging.error(f"AI PARSING FAILED: {e}\nFULL RESPONSE: {raw_text}")
            messagebox.showerror("AI Parsing Error", f"Failed to parse AI response. See app_errors.log for details.")
            return None

        # In your services/ai_handler.py file, add this new method to the AIHandler class

    def structure_text_batch_to_questions(self, batched_raw_text):
        """
            Takes a single large string containing multiple OCR'd questions and uses
            the language model to return a LIST of structured question JSON objects.
            """
        print("--- STEP 2: Sending BATCH of text to Gemini (API/Low-Cost) for structuring...")
        if not self.model:
            messagebox.showerror("AI Error", "Gemini model is not configured.")
            return None

        if self.controller:
            self.controller.increment_api_count()
        # This new prompt instructs the AI to handle a batch and return a list of JSONs
        prompt = f"""
            Analyze the following text, which contains one or more raw OCR extracts from multiple-choice question screenshots, separated by '---'.

            Your task is to process EACH extract individually and return a single, valid JSON array (a Python list of dictionaries) containing a JSON object for EACH question.

            For each question, follow these rules:
            1. Identify the main question text.
            2. Identify the 4 individual multiple-choice options.
            3. Determine which option is the correct answer from the context.
            4. Infer a general topic and a specific sub-topic.

            The final output MUST be a single JSON array. Each object in the array must have the following keys: "question", "options", "correct_answer_index", "topic", "sub_topic".

            Here is the batched raw text to analyze:
            ---
            {batched_raw_text}
            ---
            """

        ai_response_text = ""
        try:
            response = self.model.generate_content(prompt)
            ai_response_text = response.text

            # This regex now looks for a JSON list, starting with [ and ending with ]
            json_match = re.search(r'\[.*\]', ai_response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(0)
                # This should return a list of dictionaries
                return json.loads(json_text)
            else:
                raise ValueError("No valid JSON array found in the AI's response.")

        except Exception as e:
            logging.error(f"AI BATCH PARSING FAILED: {e}\nFULL RESPONSE: {ai_response_text}")
            # Do not show a messagebox for batch errors, just log and return None
            return None

    def get_explanation(self, q_data):
        """
        Takes a question dictionary and asks the AI to generate a
        detailed explanation for it, with improved error logging.
        """
        if not self.model:
            return "Could not generate explanation: AI Model not available."

        if self.controller:
            self.controller.increment_api_count()

        try:
            prompt = f"""You are a helpful tutor. Explain the correct answer for the following question. If it's a GK question, provide context. If Math/Reasoning, explain the steps to solve it. If it's an English grammar question, explain the relevant grammar rule,additionally ask 1 active recall question realted to it of ssc cgl with solution (best if it is a pyq of ssc and dont mention ssc cgl explicitily and keep the active recall question to of the similar topic of the question and not just any random question) and keep it crisp and to the point(dont use asterisk, bold or italics ),.\n\nQUESTION: {q_data.get('question_text', '')}
            \nOPTIONS: {q_data.get('options', [])}
            \nCORRECT ANSWER is option {q_data.get('correct_answer_index')}: "{q_data.get('options', [])[q_data.get('correct_answer_index')]}" """


            response = self.model.generate_content(prompt)

            # --- NEW: Check for safety blocks from the API ---
            if response.prompt_feedback and response.prompt_feedback.block_reason:
                error_msg = f"Explanation blocked. Reason: {response.prompt_feedback.block_reason.name}"
                print(f"DEBUG: {error_msg}")  # Print to console for immediate feedback
                logging.error(error_msg)
                return None  # Signal failure

            return response.text

        except Exception as e:
            # This will catch other errors, like the 429 rate limit error
            error_msg = f"Error getting explanation from AI: {e}"
            print(f"DEBUG: {error_msg}")  # Print to console for immediate feedback
            logging.error(error_msg)
            return None
