
import tkinter as tk
from tkinter import filedialog
import logging
import queue
import threading

from gui.log_handler import QueueHandler
from gui.results_view import ResultsView
from utils import setup_logging


class JobVisionApp:

    def __init__(self):

        self.root = tk.Tk()

        self.root.title("JobVision Analyzer")
        self.root.geometry("800x600")
        self.root.minsize(650, 450)

        self.resume_path = None
        self.results_view = None

        self.log_queue = queue.Queue()

        self.gui_handler = QueueHandler(self.log_queue)
        setup_logging(self.gui_handler)

        self.create_widgets()

        self.root.after(100, self.process_logs)
        self.root.after(100, self.select_resume)

    def create_widgets(self):

        # صفحه اصلی اسکرول‌دار
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(main_frame)
        scrollbar.pack(side="right", fill="y")

        self.canvas = tk.Canvas(
            main_frame,
            yscrollcommand=scrollbar.set,
            highlightthickness=0
        )

        self.canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.config(command=self.canvas.yview)

        # محتوای اصلی
        self.content_frame = tk.Frame(self.canvas)

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.content_frame,
            anchor="nw"
        )

        self.content_frame.bind(
            "<Configure>",
            self.update_scroll_region
        )

        self.canvas.bind(
            "<Configure>",
            self.update_canvas_width
        )

        self.canvas.bind("<Enter>", self.enable_mousewheel)
        self.canvas.bind("<Leave>", self.disable_mousewheel)

        # عنوان برنامه
        title_label = tk.Label(
            self.content_frame,
            text="JobVision Analyzer",
            font=("Arial", 20, "bold")
        )
        title_label.pack(pady=20)

        # وضعیت برنامه
        self.status_label = tk.Label(
            self.content_frame,
            text="در انتظار انتخاب رزومه...",
            font=("Arial", 12)
        )
        self.status_label.pack(pady=10)

        # گزارش اجرا
        log_label = tk.Label(
            self.content_frame,
            text="گزارش اجرای برنامه",
            font=("Arial", 12, "bold")
        )
        log_label.pack(pady=(25, 5))

        log_frame = tk.Frame(self.content_frame)
        log_frame.pack(
            fill="x",
            padx=20,
            pady=10
        )

        log_scrollbar = tk.Scrollbar(log_frame)
        log_scrollbar.pack(side="right", fill="y")

        self.log_text = tk.Text(
            log_frame,
            wrap="word",
            yscrollcommand=log_scrollbar.set,
            state="disabled",
            font=("Tahoma", 10),
            height=12
        )

        self.log_text.pack(
            side="left",
            fill="both",
            expand=True
        )

        log_scrollbar.config(command=self.log_text.yview)

        # محل نمایش نتایج
        self.results_frame = tk.Frame(self.content_frame)
        self.results_frame.pack(
            fill="x",
            expand=True
        )

    def update_scroll_region(self, event=None):

        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def update_canvas_width(self, event):

        self.canvas.itemconfig(
            self.canvas_window,
            width=event.width
        )

    def enable_mousewheel(self, event=None):

        self.canvas.bind_all(
            "<MouseWheel>",
            self.scroll_canvas
        )

    def disable_mousewheel(self, event=None):

        self.canvas.unbind_all("<MouseWheel>")

    def scroll_canvas(self, event):

        self.canvas.yview_scroll(
            int(-1 * (event.delta / 120)),
            "units"
        )

    def select_resume(self):

        self.resume_path = filedialog.askopenfilename(
            parent=self.root,
            title="انتخاب فایل رزومه",
            filetypes=[("PDF files", "*.pdf")]
        )

        if not self.resume_path:
            self.root.destroy()
            return

        self.status_label.config(
            text="رزومه انتخاب شد؛ پردازش در حال شروع..."
        )

        logging.info("رزومه انتخاب شد.")
        logging.info("شروع پردازش JobVision...")

        thread = threading.Thread(
            target=self.run_pipeline,
            daemon=True
        )
        thread.start()

    def run_pipeline(self):

        try:
            from main import run_pipeline

            results = run_pipeline(self.resume_path)

            self.log_queue.put(("finished", results))

        except Exception:
            logging.exception("خطا در اجرای پردازش.")
            self.log_queue.put(("error", None))

    def process_logs(self):

        while True:
            try:
                message = self.log_queue.get_nowait()

            except queue.Empty:
                break

            if isinstance(message, tuple):

                if message[0] == "finished":

                    self.status_label.config(
                        text="پردازش با موفقیت به پایان رسید."
                    )

                    logging.info("پردازش تمام شد.")

                    self.results_view = ResultsView(
                        self.results_frame
                    )

                elif message[0] == "error":

                    self.status_label.config(
                        text="پردازش با خطا مواجه شد."
                    )

                continue

            self.log_text.config(state="normal")
            self.log_text.insert("end", message + "\n")
            self.log_text.see("end")
            self.log_text.config(state="disabled")

        self.root.after(100, self.process_logs)

    def run(self):

        self.root.mainloop()


if __name__ == "__main__":

    app = JobVisionApp()
    app.run()
