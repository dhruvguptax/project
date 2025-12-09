"""
mental_health_tracker_no_history.py
Windows-friendly Tkinter app (CURRENT SESSION ONLY)
Requires: matplotlib
Run: pip install matplotlib
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import datetime
import os
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# ---------- Tooltip Class for UI Polish ----------
class ToolTip(object):
    """
    Create a tooltip for a given widget.
    """
    def __init__(self, widget, text='widget info'):
        self.widget = widget
        self.text = text
        self.widget.bind('<Enter>', self.enter)
        self.widget.bind('<Leave>', self.close)
        self.tw = None

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.close()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(500, self.show)

    def unschedule(self):
        id = self.id
        self.id = None
        if id:
            self.widget.after_cancel(id)

    def show(self):
        x, y, cx, cy = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        # creates a toplevel window
        self.tw = tk.Toplevel(self.widget)
        # Leaves only the label and removes the app window
        self.tw.wm_overrideredirect(True)
        self.tw.wm_geometry("+%d+%d" % (x, y))
        label = tk.Label(self.tw, text=self.text, justify='left',
                         background="#ffffe0", relief='solid', borderwidth=1,
                         font=("tahoma", "8", "normal"))
        label.pack(ipadx=1)

    def close(self, event=None):
        if self.tw:
            self.tw.destroy()
        self.tw = None

# ---------- Constants & Questions ----------

PHQ9_QUESTIONS = [
    "Little interest or pleasure in doing things",
    "Feeling down, depressed, or hopeless",
    "Trouble sleeping or sleeping too much",
    "Feeling tired or having little energy",
    "Poor appetite or overeating",
    "Feeling bad about yourself — or that you are a failure or have let yourself or your family down",
    "Trouble concentrating on things, such as reading the newspaper or watching television",
    "Moving or speaking so slowly that other people could have noticed — or the opposite — being so fidgety or restless that you have been moving around a lot more than usual",
    "Thoughts that you would be better off dead or of hurting yourself in some way"
]

GAD7_QUESTIONS = [
    "Feeling nervous, anxious, or on edge",
    "Not being able to stop or control worrying",
    "Worrying too much about different things",
    "Trouble relaxing",
    "Being so restless that it's hard to sit still",
    "Becoming easily annoyed or irritable",
    "Feeling afraid as if something awful might happen"
]

OPTIONS = [("0 - Not at all", 0),
           ("1 - Several days", 1),
           ("2 - More than half the days", 2),
           ("3 - Nearly every day", 3)]

PHQ9_RANGES = [
    ("Minimal", 0, 4),
    ("Mild", 5, 9),
    ("Moderate", 10, 14),
    ("Moderately Severe", 15, 19),
    ("Severe", 20, 27)
]

GAD7_RANGES = [
    ("Minimal", 0, 4),
    ("Mild", 5, 9),
    ("Moderate", 10, 14),
    ("Severe", 15, 21)
]

# ---------- Utilities: categories, recommendations ----------

def phq9_severity(score):
    if score is None:
        return "—"
    for name, low, high in PHQ9_RANGES:
        if low <= score <= high:
            return f"{name} Depression"
    return "Unknown"

def gad7_severity(score):
    if score is None:
        return "—"
    for name, low, high in GAD7_RANGES:
        if low <= score <= high:
            return f"{name} Anxiety"
    return "Unknown"

def make_recommendation(phq_cat, gad_cat):
    recs = []
    if "Minimal" in phq_cat and "Minimal" in gad_cat:
        recs.append("No immediate clinical action usually required. Continue monitoring and self-care.")
    else:
        recs.append("If symptoms are moderate or worse, consider contacting a mental health professional.")
    if "Severe" in phq_cat or "Severe" in gad_cat:
        recs.append("If you are having thoughts of harming yourself, seek help immediately or contact emergency services (e.g., 911).")
    recs.append("Maintain good habits (sleep, movement, social contact). This tool is for self-assessment only and is NOT a diagnosis.")
    return "\n".join(recs)

# HISTORY HANDLERS REMOVED

# ---------- Question Window (modal-like) ----------

class QuestionDialog(tk.Toplevel):
    def __init__(self, master, title, questions, callback):
        super().__init__(master)
        self.callback = callback
        self.questions = questions
        self.index = 0
        self.score = 0
        self.selected = tk.IntVar(value=-1)
        self.title(title)
        self.resizable(False, False)

        self._build_ui()
        self.grab_set()
        self.transient(master)

    def _build_ui(self):
        pad = 10
        frame = ttk.Frame(self, padding=pad)
        frame.pack(fill="both", expand=True)

        self.q_label = ttk.Label(frame, text=self.questions[0], wraplength=520, font=("Arial", 12))
        self.q_label.pack(pady=(0,8))

        self.option_vars = []
        for text, val in OPTIONS:
            rb = ttk.Radiobutton(frame, text=text, variable=self.selected, value=val)
            rb.pack(anchor="w", pady=2)

        nav = ttk.Frame(frame)
        nav.pack(fill="x", pady=(12,0))
        ttk.Button(nav, text="Back", command=self.on_back).pack(side="left")
        ttk.Button(nav, text="Next", command=self.on_next).pack(side="right")

    def on_back(self):
        if self.index == 0:
            self.destroy()
            return
        pass  

    def on_next(self):
        val = self.selected.get()
        if val == -1:
            messagebox.showwarning("Answer required", "Please choose an option before continuing.")
            return
        
        if not hasattr(self, "answers"):
            self.answers = [None] * len(self.questions)
        self.answers[self.index] = val

        self.index += 1
        if self.index < len(self.questions):
            self.q_label.config(text=self.questions[self.index])
            self.selected.set(-1)
        else:
            # finished -> compute score
            total = sum(x if x is not None else 0 for x in self.answers)
            self.callback(total)
            self.destroy()

# ---------- Main App ----------

class MHApp:
    def __init__(self, root):
        self.root = root
        root.title("Mental Health Tracker — PHQ-9 + GAD-7 (Current Session)")
        root.geometry("1000x700")
        self.phq9_score = None
        self.gad7_score = None

        self._build_ui()
        self._refresh_dashboard()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill="x")

        title = ttk.Label(top, text="Mental Health Tracker", font=("Arial", 18, "bold"))
        title.pack(side="left")
        ts_label = ttk.Label(top, text=f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        ts_label.pack(side="right")

        main = ttk.Frame(self.root, padding=8)
        main.pack(fill="both", expand=True)

        # Left Controls Panel
        left = ttk.Frame(main)
        left.pack(side="left", fill="y", padx=(0,8))

        ttk.Label(left, text="Controls", font=("Arial", 12, "bold")).pack(pady=(2,6))
        
        # Testing
        btn_phq = ttk.Button(left, text="Start PHQ-9", width=22, command=self.start_phq)
        btn_phq.pack(pady=4)
        ToolTip(btn_phq, "Start the Patient Health Questionnaire (Depression) test (9 questions).")
        
        btn_gad = ttk.Button(left, text="Start GAD-7", width=22, command=self.start_gad)
        btn_gad.pack(pady=4)
        ToolTip(btn_gad, "Start the General Anxiety Disorder test (7 questions).")
        
        # Separator 1
        ttk.Separator(left, orient='horizontal').pack(fill='x', pady=6)
        
        # Action - Renamed from Compute & Save
        btn_compute = ttk.Button(left, text="Compute & Reset Input", width=22, command=self.compute_results)
        btn_compute.pack(pady=6)
        ToolTip(btn_compute, "View the final analysis, then clear the input scores to start fresh.")
        
        # Separator 2
        ttk.Separator(left, orient='horizontal').pack(fill='x', pady=6)
        
        # Export
        btn_report = ttk.Button(left, text="Save Text Report", width=22, command=self.save_report_dialog)
        btn_report.pack(pady=4)
        ToolTip(btn_report, "Export a text summary of the current session's scores.")
        
        btn_charts = ttk.Button(left, text="Export charts as PNG", width=22, command=self.export_charts)
        btn_charts.pack(pady=4)
        ToolTip(btn_charts, "Save the current visualization dashboard as a PNG image file.")
        
        # Separator 3
        ttk.Separator(left, orient='horizontal').pack(fill='x', pady=6)
        
        # Maintenance - Removed Clear History
        btn_quit = ttk.Button(left, text="Quit", width=22, command=self.root.quit)
        btn_quit.pack(pady=8)

        # Right area: results, scales, and charts
        right = ttk.Frame(main)
        right.pack(side="right", fill="both", expand=True)

        # result text area (Added styling for distinction)
        res_area = ttk.Frame(right, borderwidth=2, relief="groove")
        res_area.pack(fill="x", pady=(0,8))
        self.results_text = tk.Text(res_area, height=7, wrap="word", font=("Courier New", 10), 
                                    bg="#f7f7f7", padx=5, pady=5)
        self.results_text.pack(fill="x")
        self.results_text.insert("1.0", "Complete both PHQ-9 and GAD-7 and click 'Compute & Reset Input' to see output here.")
        self.results_text.config(state="disabled")

        # charts area (matplotlib canvas)
        charts_area = ttk.Frame(right)
        charts_area.pack(fill="both", expand=True)
        self.fig = Figure(figsize=(7.5,6.5), dpi=100) 
        self.canvas = FigureCanvasTkAgg(self.fig, master=charts_area)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True)

    # ---------- dialog triggers ----------

    def start_phq(self):
        self.phq9_score = None 
        dlg = QuestionDialog(self.root, "PHQ-9 (Depression) — Answer honestly for last 2 weeks", PHQ9_QUESTIONS, self._phq_done)

    def start_gad(self):
        self.gad7_score = None
        dlg = QuestionDialog(self.root, "GAD-7 (Anxiety) — Answer honestly for last 2 weeks", GAD7_QUESTIONS, self._gad_done)

    def _phq_done(self, score):
        self.phq9_score = score
        messagebox.showinfo("PHQ-9 recorded", f"PHQ-9 score recorded: {score}/27")
        self._refresh_dashboard()

    def _gad_done(self, score):
        self.gad7_score = score
        messagebox.showinfo("GAD-7 recorded", f"GAD-7 score recorded: {score}/21")
        self._refresh_dashboard()

    # ---------- core: compute, save, plotting ----------

    def compute_results(self):
        if self.phq9_score is None or self.gad7_score is None:
            messagebox.showwarning("Incomplete", "Please complete both PHQ-9 and GAD-7 before computing results.")
            return
        
        # Computation is handled in _refresh_dashboard, here we just show confirmation and reset.
        messagebox.showinfo("Computed", "Results displayed. Scores will now be reset.")
        
        # Reset scores after computing and displaying
        self.phq9_score = None
        self.gad7_score = None
        self._refresh_dashboard()

    def _refresh_dashboard(self):
        self.results_text.config(state="normal")
        self.results_text.delete("1.0", "end")
        
        # Since history is removed, we only care about the current session scores
        phq_score = self.phq9_score
        gad_score = self.gad7_score

        if phq_score is None and gad_score is None:
            phq_display = "—"
            gad_display = "—"
            source_note = "No Input Recorded"
            action_note = "Start tests to record a new entry."
        else:
            phq_display = f"{phq_score}/27" if phq_score is not None else "—"
            gad_display = f"{gad_score}/21" if gad_score is not None else "—"
            source_note = "Current Session Input"
            action_note = "Click 'Compute & Reset Input' to finalize analysis or continue testing."

        # 2. Calculate categories and normalized scores
        phq_cat = phq9_severity(phq_score)
        gad_cat = gad7_severity(gad_score)
        phq_norm = (phq_score / 27 * 100) if phq_score is not None else None
        gad_norm = (gad_score / 21 * 100) if gad_score is not None else None

        # 3. Build text output
        lines = []
        lines.append(f"**{source_note}**")
        lines.append("-----------------------------------------------------")
        lines.append(f"  PHQ-9: **{phq_display}**")
        lines.append(f"    Category: {phq_cat}")
        if phq_norm is not None:
            lines.append(f"    Normalized: {phq_norm:.1f}%")
            
        lines.append(f"  GAD-7: **{gad_display}**")
        lines.append(f"    Category: {gad_cat}")
        if gad_norm is not None:
            lines.append(f"    Normalized: {gad_norm:.1f}%")
            
        lines.append("-----------------------------------------------------")
        lines.append(f"**Action Note:** {action_note}")
        lines.append("")
        
        lines.append("Recommendations / Notes:")
        lines.append(make_recommendation(phq_cat, gad_cat))
        
        self.results_text.insert("1.0", "\n".join(lines))
        self.results_text.config(state="disabled")

        # 4. Redraw charts (no history data needed)
        self._draw_charts(phq_score, gad_score)

    def _draw_charts(self, phq_score_current, gad_score_current):
        self.fig.clear()
        
        # Subplot Layout: Only need Normalized Bar and two Scales
        ax_top = self.fig.add_axes([0.06, 0.70, 0.9, 0.25])   # Normalized Bars (Top)
        ax_mid = self.fig.add_axes([0.06, 0.38, 0.9, 0.25])  # PHQ-9 Scale (Middle)
        ax_bot = self.fig.add_axes([0.06, 0.05, 0.9, 0.25])  # GAD-7 Scale (Bottom)

        # 1. Normalized Scores Bar Chart
        phq_val = (phq_score_current/27*100) if phq_score_current is not None else 0
        gad_val = (gad_score_current/21*100) if gad_score_current is not None else 0
        ax_top.bar(["PHQ-9","GAD-7"], [phq_val, gad_val], color=["#6fa8dc", "#f6c85f"])
        ax_top.set_ylim(0, 100)
        ax_top.set_ylabel("Normalized Score (%)", fontsize=9)
        ax_top.set_title("Normalized Score — Current Session", fontsize=11, fontweight='bold')
        ax_top.tick_params(axis='x', labelsize=10)
        ax_top.tick_params(axis='y', labelsize=8)

        # 2. PHQ-9 scale visualization
        self._draw_scale(ax_mid, PHQ9_RANGES, 27, phq_score_current, y_label="PHQ-9 Depression Scale (0–27)")

        # 3. GAD-7 scale visualization
        self._draw_scale(ax_bot, GAD7_RANGES, 21, gad_score_current, y_label="GAD-7 Anxiety Scale (0–21)")
        
        self.fig.tight_layout(rect=[0, 0, 1, 1], pad=0.5) 
        self.canvas.draw()

    # Shared function for drawing the scales
    def _draw_scale(self, ax, ranges, max_score, user_score, y_label="Scale"):
        ax.clear()
        ax.set_xlim(0, max_score)
        ax.set_ylim(0, 1)
        ax.get_yaxis().set_visible(False)
        ax.set_ylabel(y_label, rotation=90, fontsize=10, fontweight='bold', labelpad=10) 
        
        palette = ["#cfe9c7", "#fff1b8", "#ffd6a5", "#fbb4b4", "#ff8fa3"] 
        
        # Draw colored blocks and text
        for i, (name, low, high) in enumerate(ranges):
            color = palette[i % len(palette)]
            ax.barh(0.5, width=(high - low), left=low, height=0.6, color=color, edgecolor="k", alpha=0.9)
            ax.text((low + high) / 2, 0.5, name, ha="center", va="center", fontsize=9, fontweight="bold")
            
        # Draw user marker (if provided)
        if user_score is not None:
            u = min(max(user_score, 0), max_score)
            ax.plot([u, u], [0.05, 0.95], color="k", linewidth=2, linestyle='--')
            ax.scatter([u], [0.5], s=100, facecolors='#333333', edgecolors='white', linewidths=1.5, zorder=5)
            # Annotate score above the scale
            ax.text(u, 0.92, f"Score: {user_score}", ha="center", va="bottom", fontsize=9, 
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", alpha=0.9, edgecolor="none"))
                    
        ax.set_xlabel("Score", fontsize=9)
        ax.set_xticks(range(0, max_score+1, max(1, max_score//6)))
        ax.tick_params(axis='x', labelsize=8)
        ax.set_yticks([])

    # ---------- report & export ----------

    def build_text_report(self):
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = []
        lines.append("=== Mental Health Assessment Report ===")
        lines.append(f"Generated: {now}")
        lines.append("")
        
        phq_report_score = self.phq9_score
        gad_report_score = self.gad7_score
        current_note = "Current Session Input"

        phq_report_cat = phq9_severity(phq_report_score)
        gad_report_cat = gad7_severity(gad_report_score)
        
        lines.append(f"--- Results ({current_note}) ---")
        lines.append(f" PHQ-9: {phq_report_score if phq_report_score is not None else '—' } / 27")
        lines.append(f" Category: {phq_report_cat}")
        lines.append(f" GAD-7: {gad_report_score if gad_report_score is not None else '—'} / 21")
        lines.append(f" Category: {gad_report_cat}")
        
        lines.append("")
        lines.append("--- Recommendations / Notes ---")
        lines.append(make_recommendation(phq_report_cat, gad_report_cat))
        lines.append("")
            
        lines.append("Disclaimer: This tool is for self-assessment only and is NOT a diagnosis.")
        return "\n".join(lines)

    def save_report_dialog(self):
        s = self.build_text_report()
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text file","*.txt")], title="Save report as...")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(s)
                messagebox.showinfo("Saved", f"Report saved to:\n{path}")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def export_charts(self):
        self._refresh_dashboard() 
        path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG image","*.png")], title="Export charts as PNG")
        if not path:
            return
        try:
            self.fig.savefig(path, dpi=150)
            messagebox.showinfo("Saved", f"Charts exported to:\n{path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---------- maintenance ----------

    # Clear history function removed

# ---------- Run ----------

def main():
    root = tk.Tk()
    style = ttk.Style()
    style.theme_use('clam')
    app = MHApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()