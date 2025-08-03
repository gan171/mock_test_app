import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from tkinter import messagebox

import customtkinter as ctk
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from components.custom_dialogs import TestSetupDialog
from pages.base_page import Page
from theme import Theme


class SubjectPage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, columnspan=2, padx=20, pady=10, sticky="ew")
        ctk.CTkButton(top_frame, text="< Back to Main Menu",
                      command=lambda: self.controller.show_frame("WelcomePage")).pack(side="left")
        self.title_label = ctk.CTkLabel(top_frame, text="", font=ctk.CTkFont(**Theme.H2_FONT))
        self.title_label.pack(side="left", expand=True)

        charts_frame = ctk.CTkFrame(self, fg_color="transparent")
        charts_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        charts_frame.grid_rowconfigure(0, weight=1)
        charts_frame.grid_rowconfigure(1, weight=1)
        charts_frame.grid_columnconfigure(0, weight=1)

        self.donut_frame = ctk.CTkFrame(charts_frame)
        self.donut_frame.grid(row=0, column=0, sticky="nsew", pady=5)
        self.activity_frame = ctk.CTkFrame(charts_frame)
        self.activity_frame.grid(row=1, column=0, sticky="nsew", pady=5)

        right_panel = ctk.CTkFrame(self)
        right_panel.grid(row=1, column=1, padx=20, pady=10, sticky="ns")
        right_panel.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(right_panel, text="Subject Stats", font=ctk.CTkFont(**Theme.H3_FONT)).pack(pady=10)
        self.stats_label = ctk.CTkLabel(right_panel, text="", font=ctk.CTkFont(**Theme.BODY_FONT))
        self.stats_label.pack(pady=5, padx=10)

        ctk.CTkLabel(right_panel, text="Focus Areas", font=ctk.CTkFont(**Theme.H3_FONT)).pack(pady=(20, 5))
        self.focus_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        self.focus_frame.pack(fill="x", expand=True, padx=10)

        ctk.CTkLabel(right_panel, text="Actions", font=ctk.CTkFont(**Theme.H3_FONT)).pack(pady=(20, 5))
        action_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        action_frame.pack(fill="x", pady=10, padx=20)
        ctk.CTkButton(action_frame, text="Start Study Session (Test)", command=self.start_study_session, height=40,
                      font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(fill="x", pady=Theme.BUTTON_PADY)
        ctk.CTkButton(action_frame, text="Learn & Review (Flashcards)", command=self.start_learn_session, height=40,
                      fg_color=Theme.INFO_COLOR, font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(fill="x",
                                                                                             pady=Theme.BUTTON_PADY)
        ctk.CTkButton(action_frame, text="Add New Question", command=self.add_new_question, height=40).pack(fill="x",
                                                                                                            pady=Theme.BUTTON_PADY)
        ctk.CTkButton(action_frame, text="Manage All Questions", command=self.review_questions, height=40,
                      fg_color=Theme.NEUTRAL_COLOR).pack(fill="x", pady=Theme.BUTTON_PADY)

        fig_bg, text_color = ("#2b2b2b", "white") if ctk.get_appearance_mode() == "Dark" else ("#ebebeb", "black")
        self.donut_fig = plt.Figure(figsize=(5, 4), dpi=100, facecolor=fig_bg)
        self.donut_ax = self.donut_fig.add_subplot(111, facecolor=fig_bg)
        self.donut_canvas = FigureCanvasTkAgg(self.donut_fig, master=self.donut_frame)
        self.donut_canvas.get_tk_widget().pack(fill="both", expand=True)

        self.activity_fig = plt.Figure(figsize=(5, 4), dpi=100, facecolor=fig_bg)
        self.activity_ax = self.activity_fig.add_subplot(111, facecolor=fig_bg)
        self.activity_canvas = FigureCanvasTkAgg(self.activity_fig, master=self.activity_frame)
        self.activity_canvas.get_tk_widget().pack(fill="both", expand=True)

    def on_show(self, context=None):
        """Called when this page is raised, to refresh its data."""
        if self.controller.current_subject:
            self.update_for_subject(self.controller.current_subject)

    def update_for_subject(self, subject):
        self.title_label.configure(text=f"{subject} Hub")
        questions = self.question_store.get_all_questions(topic_filter=subject)
        self.stats_label.configure(text=f"{len(questions)} saved questions")
        self.update_charts(questions)

    def update_charts(self, questions):
        text_color = "white" if ctk.get_appearance_mode() == "Dark" else "black"

        # --- Knowledge Breakdown Donut Chart ---
        self.donut_ax.clear()
        status_counts = defaultdict(int)
        for q in questions: status_counts[q['mastered_status']] += 1
        if not status_counts:
            self.donut_ax.text(0.5, 0.5, "No questions yet.", ha='center', va='center', color=text_color)
        else:
            labels = list(status_counts.keys())
            sizes = list(status_counts.values())
            total = sum(sizes)

            def absolute_value(pct):
                value = int(round(pct / 100. * total))
                return f'{value}\n({pct:.1f}%)'

            colors = [Theme.INFO_COLOR, Theme.WARNING_COLOR, Theme.SUCCESS_COLOR]
            self.donut_ax.pie(sizes, labels=labels, autopct=absolute_value, startangle=90, colors=colors,
                              textprops={'color': "white"})
            self.donut_ax.set_title("Mastery Breakdown", color=text_color)
        self.donut_fig.tight_layout()
        self.donut_canvas.draw()

        # --- Weekly Activity Line Chart ---
        self.activity_ax.clear()
        activity = defaultdict(int)
        today = date.today()
        for q in questions:
            if 'performance_history' in q:
                for record in q['performance_history']:
                    try:
                        record_date = datetime.fromisoformat(record['date']).date()
                        if (today - record_date).days < 7: activity[record_date.strftime("%a")] += 1
                    except:
                        continue

        last_7_days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
        day_labels = [d.strftime("%a") for d in last_7_days]
        counts = [activity.get(day_label, 0) for day_label in day_labels]

        if not any(counts):
            self.activity_ax.text(0.5, 0.5, "No activity in the last 7 days.", ha='center', va='center',
                                  color=text_color, wrap=True)
        else:
            self.activity_ax.bar(day_labels, counts, color=Theme.SUCCESS_COLOR)
            self.activity_ax.set_ylabel("Questions Answered", color=text_color)
            self.activity_ax.set_title("Your Weekly Consistency", color=text_color)
        for spine in self.activity_ax.spines.values(): spine.set_color('gray')
        self.activity_ax.tick_params(axis='x', colors=text_color)
        self.activity_ax.tick_params(axis='y', colors=text_color)
        self.activity_fig.tight_layout()
        self.activity_canvas.draw()

        # --- Focus Areas Panel ---
        for widget in self.focus_frame.winfo_children(): widget.destroy()
        stats = defaultdict(lambda: {'correct': 0, 'total': 0, 'times': []})
        for q in questions:
            sub_topic = (q.get("sub_topic") or "Uncategorized").strip()
            if sub_topic and 'performance_history' in q:
                for record in q['performance_history']:
                    stats[sub_topic]['total'] += 1
                    if record['correct']: stats[sub_topic]['correct'] += 1
                    if isinstance(record.get('time_taken'), (int, float)): stats[sub_topic]['times'].append(
                        record.get('time_taken'))

        accuracies = {st: (data['correct'] / data['total']) * 100 for st, data in stats.items() if data['total'] > 2}
        avg_times = {st: np.mean(data['times']) for st, data in stats.items() if len(data['times']) > 2}
        weakest = sorted(accuracies.items(), key=lambda item: item[1])[:3]
        slowest = sorted(avg_times.items(), key=lambda item: item[1], reverse=True)[:3]

        ctk.CTkLabel(self.focus_frame, text="Weakest Areas (Accuracy):", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(
            anchor="w")
        if not weakest:
            ctk.CTkLabel(self.focus_frame, text="Not enough data.").pack(anchor="w", padx=10)
        else:
            for sub_topic, acc in weakest:
                ctk.CTkLabel(self.focus_frame, text=f"  - {sub_topic}: {acc:.0f}%").pack(anchor="w", padx=10)

        ctk.CTkLabel(self.focus_frame, text="Slowest Areas (Time):", font=ctk.CTkFont(**Theme.BUTTON_FONT)).pack(
            anchor="w", pady=(15, 0))
        if not slowest:
            ctk.CTkLabel(self.focus_frame, text="Not enough data.").pack(anchor="w", padx=10)
        else:
            for sub_topic, t in slowest:
                ctk.CTkLabel(self.focus_frame, text=f"  - {sub_topic}: {t:.1f}s").pack(anchor="w", padx=10)

    def add_new_question(self):
        self.controller.go_to_processing_page(subject=self.controller.current_subject)

    def review_questions(self):
        self.controller.frames["ReviewPage"].load_questions(
            self.controller.current_subject)
        self.controller.show_frame("ReviewPage")

    def start_learn_session(self):
        self.controller.go_to_learn_page(subject=self.controller.current_subject)

        # In file: pages/subject_page.py
        # Inside the SubjectPage class

        # In file: pages/subject_page.py
        # Inside the SubjectPage class

    def start_study_session(self):
        # --- THIS IS THE FIX ---
        # The logic is now simpler here. We just create the new dialog
        # and pass it the tools it needs to manage itself.
        dialog = TestSetupDialog(
            parent=self.controller,
            subject=self.controller.current_subject,
            question_store=self.question_store
        )
        config = dialog.get_config()

        if config:
            # The session creation logic below now uses the config from the new dialog
            all_questions = self.question_store.get_all_questions(topic_filter=self.controller.current_subject)
            today_str = str(date.today())
            questions_available_for_today = [q for q in all_questions if
                                             q.get('learning_data', {}).get('last_reviewed') != today_str]

            session_pool = []
            filter_choice = config["sub_topic_filter"]

            if filter_choice == "-- BOOKMARKED QUESTIONS --":
                session_pool = self.question_store.get_all_questions(topic_filter=self.controller.current_subject,
                                                                     bookmarked_only=True)
            elif filter_choice == "-- All Due & New Questions --":
                due_q = [q for q in questions_available_for_today if
                         'learning_data' in q and q['learning_data'].get('next_review_date',
                                                                         today_str) <= today_str]
                new_q = [q for q in questions_available_for_today if 'learning_data' not in q]
                session_pool = due_q + new_q
            else:
                session_pool = [q for q in questions_available_for_today if
                                (q.get("sub_topic") or "") == filter_choice]

            random.shuffle(session_pool)
            session_questions = session_pool[:config["total_questions"]]

            if not session_questions:
                messagebox.showinfo("No Questions Found", "No questions match your selected criteria.")
                return

            self.controller.frames["MockTestPage"].start_session(session_questions, "SubjectPage")
            self.controller.show_frame("MockTestPage")