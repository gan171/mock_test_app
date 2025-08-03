# In file: pages/dashboard_page.py
import customtkinter as ctk
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from collections import defaultdict
from datetime import date, datetime, timedelta

from pages.base_page import Page
from theme import Theme

class DashboardPage(Page):
    def __init__(self, parent, controller, **kwargs):
        super().__init__(parent, controller, **kwargs)
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Top frame for title and back button
        top_frame = ctk.CTkFrame(self, fg_color="transparent")
        top_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        ctk.CTkButton(top_frame, text="< Back to Menu", command=lambda: self.controller.show_frame("WelcomePage")).pack(
            side="left")
        ctk.CTkLabel(top_frame, text="Performance Dashboard", font=ctk.CTkFont(**Theme.H2_FONT)).pack(side="left",
                                                                                                      expand=True)

        # Tab View for organizing charts
        self.tab_view = ctk.CTkTabview(self, anchor="w")
        self.tab_view.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        self.tab_view.add("Insights")
        self.tab_view.add("Progress Trends")

        # --- Insights Tab Content ---
        insights_tab = self.tab_view.tab("Insights")
        insights_tab.grid_columnconfigure((0, 1), weight=1)
        insights_tab.grid_rowconfigure(0, weight=1)

        self.weakest_frame = ctk.CTkFrame(insights_tab)
        self.weakest_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.weakest_frame, text="Top 5 Weakest Sub-topics (by Accuracy)",
                     font=ctk.CTkFont(**Theme.H3_FONT)).pack(pady=5)
        self.weakest_canvas_frame = ctk.CTkFrame(self.weakest_frame, fg_color="transparent")
        self.weakest_canvas_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.slowest_frame = ctk.CTkFrame(insights_tab)
        self.slowest_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.slowest_frame, text="Top 5 Slowest Sub-topics (by Time)",
                     font=ctk.CTkFont(**Theme.H3_FONT)).pack(pady=5)
        self.slowest_canvas_frame = ctk.CTkFrame(self.slowest_frame, fg_color="transparent")
        self.slowest_canvas_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # --- Trends Tab Content ---
        trends_tab = self.tab_view.tab("Progress Trends")
        trends_tab.grid_columnconfigure((0, 1), weight=1)
        trends_tab.grid_rowconfigure(0, weight=1)

        self.trend_frame = ctk.CTkFrame(trends_tab)
        self.trend_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        self.donut_frame = ctk.CTkFrame(trends_tab)
        self.donut_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")

        # --- Matplotlib Figures ---
        fig_bg, text_color = ("#2b2b2b", "white") if ctk.get_appearance_mode() == "Dark" else ("#ebebeb", "black")

        self.weakest_fig = plt.Figure(figsize=(6, 5), dpi=100, facecolor=fig_bg)
        self.weakest_ax = self.weakest_fig.add_subplot(111, facecolor=fig_bg)
        self.weakest_canvas = FigureCanvasTkAgg(self.weakest_fig, master=self.weakest_canvas_frame)
        self.weakest_canvas.get_tk_widget().pack(fill="both", expand=True)

        self.slowest_fig = plt.Figure(figsize=(6, 5), dpi=100, facecolor=fig_bg)
        self.slowest_ax = self.slowest_fig.add_subplot(111, facecolor=fig_bg)
        self.slowest_canvas = FigureCanvasTkAgg(self.slowest_fig, master=self.slowest_canvas_frame)
        self.slowest_canvas.get_tk_widget().pack(fill="both", expand=True)

        self.trend_fig = plt.Figure(figsize=(8, 4), dpi=100, facecolor=fig_bg)
        self.trend_ax = self.trend_fig.add_subplot(111, facecolor=fig_bg)
        self.trend_canvas = FigureCanvasTkAgg(self.trend_fig, master=self.trend_frame)
        self.trend_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

        self.donut_fig = plt.Figure(figsize=(4, 4), dpi=100, facecolor=fig_bg)
        self.donut_ax = self.donut_fig.add_subplot(111, facecolor=fig_bg)
        self.donut_canvas = FigureCanvasTkAgg(self.donut_fig, master=self.donut_frame)
        self.donut_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    def load_data(self):
        self.controller.show_frame("DashboardPage")
        questions = self.question_store.get_all_questions()
        session_history = self.question_store.get_session_history()

        self.update_performance_charts(questions)
        self.update_trend_charts(questions, session_history)

    def update_performance_charts(self, questions):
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

        weakest = sorted(accuracies.items(), key=lambda item: item[1])[:5]
        slowest = sorted(avg_times.items(), key=lambda item: item[1], reverse=True)[:5]

        # --- THIS IS THE FIX ---
        # Added the missing title argument to both function calls
        self.plot_bar_chart(self.weakest_ax, self.weakest_fig, self.weakest_canvas, weakest, "Accuracy (%)",
                            "Top 5 Weakest Sub-topics", Theme.ERROR_COLOR)
        self.plot_bar_chart(self.slowest_ax, self.slowest_fig, self.slowest_canvas, slowest, "Avg Time (s)",
                            "Top 5 Slowest Sub-topics", Theme.WARNING_COLOR)
        # --- END OF FIX ---

    def plot_bar_chart(self, ax, fig, canvas, data, xlabel, title, color):
        ax.clear()
        text_color = "white" if ctk.get_appearance_mode() == "Dark" else "black"

        if not data:
            ax.text(0.5, 0.5, "Not enough data.\nComplete some tests!", ha='center', va='center', color=text_color)
        else:
            labels, values = zip(*data)
            ax.barh(labels, values, color=color)
            ax.set_xlabel(xlabel, color=text_color)

            # --- THIS IS THE FIX ---
            # The title from the function call is now being used here.
            ax.set_title(title, color=text_color)
            # --- END OF FIX ---

            for spine in ax.spines.values(): spine.set_color('gray')
            ax.tick_params(axis='x', colors=text_color)
            ax.tick_params(axis='y', colors=text_color)

        fig.tight_layout(pad=2.0)
        canvas.draw()

    def update_trend_charts(self, questions, history):
        text_color = "white" if ctk.get_appearance_mode() == "Dark" else "black"

        # --- Knowledge Breakdown Donut Chart ---
        self.donut_ax.clear()
        status_counts = defaultdict(int)
        for q in questions:
            status_counts[q['mastered_status']] += 1

        if not status_counts:
            self.donut_ax.text(0.5, 0.5, "No questions yet.", ha='center', va='center', color=text_color)
        else:
            labels = list(status_counts.keys())
            sizes = list(status_counts.values())
            total = sum(sizes)

            # --- THIS IS THE FIX ---
            # Custom function to show both absolute number and percentage
            def absolute_value(pct):
                value = int(round(pct / 100. * total))
                return f'{value}\n({pct:.1f}%)'

            colors = [Theme.INFO_COLOR, Theme.WARNING_COLOR, Theme.SUCCESS_COLOR]
            self.donut_ax.pie(sizes, labels=labels, autopct=absolute_value, startangle=90, colors=colors,
                              textprops={'color': "white"})
            self.donut_ax.axis('equal')
        self.donut_fig.tight_layout()
        self.donut_canvas.draw()

        # --- Weekly Activity Line Chart ---
        self.trend_ax.clear()
        activity = defaultdict(int)
        today = date.today()
        for q in questions:
            if 'performance_history' in q:
                for record in q['performance_history']:
                    try:
                        record_date = datetime.fromisoformat(record['date']).date()
                        if (today - record_date).days < 7:
                            activity[record_date.strftime("%a")] += 1
                    except:
                        continue

        last_7_days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
        day_labels = [d.strftime("%a") for d in last_7_days]
        counts = [activity.get(day_label, 0) for day_label in day_labels]

        if not any(counts):
            self.trend_ax.text(0.5, 0.5, "No activity in the last 7 days.", ha='center', va='center', color=text_color,
                               wrap=True)
        else:
            self.trend_ax.plot(day_labels, counts, marker='o', linestyle='-', color=Theme.SUCCESS_COLOR)
            self.trend_ax.set_ylabel("Questions Answered", color=text_color)
            self.trend_ax.set_title("Weekly Activity", color=text_color)
            self.trend_ax.grid(True, linestyle='--', alpha=0.3)

        for spine in self.trend_ax.spines.values(): spine.set_color('gray')
        self.trend_ax.tick_params(axis='x', colors=text_color)
        self.trend_ax.tick_params(axis='y', colors=text_color)
        self.trend_fig.tight_layout()
        self.trend_canvas.draw()
