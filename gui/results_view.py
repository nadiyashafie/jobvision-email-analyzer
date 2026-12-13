
import sqlite3
import tkinter as tk
from pathlib import Path
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "jobvision.db"


class ResultsView:

    def __init__(self, parent):

        self.parent = parent

        self.results = self.get_match_results()
        self.skill_gaps = self.get_skill_gaps()
        self.companies = self.get_matched_companies()

        self.create_widgets()

    def get_match_results(self):

        counts = {
            "match": 0,
            "partial_match": 0,
            "no_match": 0
        }

        with sqlite3.connect(DB_PATH) as conn:

            rows = conn.execute("""
                SELECT final_result, COUNT(*)
                FROM job_match_results
                GROUP BY final_result
            """).fetchall()

        for result, count in rows:

            if result in counts:
                counts[result] = count

        return counts

    def get_skill_gaps(self):

        with sqlite3.connect(DB_PATH) as conn:

            rows = conn.execute("""
                SELECT reason, required_level, occurrence_count
                FROM resume_skill_gaps
                ORDER BY occurrence_count DESC
            """).fetchall()

        return [
            (
                f"{reason} - {level}" if level else reason,
                count
            )
            for reason, level, count in rows
        ]

    def create_widgets(self):

        # قاب اصلی گزارش
        self.content_frame = tk.Frame(self.parent)
        self.content_frame.pack(
            fill="both",
            expand=True
        )

        # ساخت بخش‌های گزارش
        self.create_match_section()
        self.create_skills_section()
        self.create_companies_section()

    '''def update_scroll_region(self, event=None):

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
        )'''

    def create_match_section(self):

        # نتایج تطبیق رزومه
        frame = tk.LabelFrame(
            self.content_frame,
            text="نتایج تطبیق رزومه با آگهی‌ها",
            font=("Tahoma", 12, "bold"),
            padx=15,
            pady=15
        )

        frame.pack(fill="x", padx=20, pady=15)

        cards_frame = tk.Frame(frame)
        cards_frame.pack(fill="x")

        results = [
            ("Match", self.results["match"]),
            ("Partial Match", self.results["partial_match"]),
            ("No Match", self.results["no_match"])
        ]

        for title, count in results:

            card = tk.Frame(
                cards_frame,
                relief="groove",
                borderwidth=1,
                padx=20,
                pady=15
            )

            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=5
            )

            tk.Label(
                card,
                text=title,
                font=("Arial", 11, "bold")
            ).pack()

            tk.Label(
                card,
                text=str(count),
                font=("Arial", 20, "bold")
            ).pack(pady=5)


    def create_skills_section(self):

        # مهارت‌های موردنیاز
        skills_frame = tk.LabelFrame(
            self.content_frame,
            text="مهارت‌های قابل بهبود",
            font=("Tahoma", 12, "bold"),
            padx=15,
            pady=15
        )

        skills_frame.pack(
            fill="x",
            padx=20,
            pady=15
        )

        # قاب جدول با ارتفاع محدود
        table_frame = tk.Frame(
            skills_frame,
            height=250
        )

        table_frame.pack(fill="x", expand=True)
        table_frame.pack_propagate(False)

        # نوار اسکرول داخلی
        scrollbar = tk.Scrollbar(table_frame)
        scrollbar.pack(side="right", fill="y")

        # بوم جدول
        canvas = tk.Canvas(
            table_frame,
            yscrollcommand=scrollbar.set,
            highlightthickness=0
        )

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=canvas.yview)

        def scroll_skills(event):
            canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )


        def enable_scroll(event):
            canvas.bind_all("<MouseWheel>", scroll_skills)


        def disable_scroll(event):
            canvas.unbind_all("<MouseWheel>")


        canvas.bind("<Enter>", enable_scroll)
        canvas.bind("<Leave>", disable_scroll)

        # محتوای جدول
        table = tk.Frame(canvas)

        canvas_window = canvas.create_window(
            (0, 0),
            window=table,
            anchor="nw"
        )

        table.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfig(
                canvas_window,
                width=event.width
            )
        )

        # عنوان ستون‌ها
        tk.Label(
            table,
            text="مهارت موردنیاز",
            font=("Tahoma", 10, "bold"),
            relief="groove",
            padx=10,
            pady=8
        ).grid(row=0, column=0, sticky="nsew")

        tk.Label(
            table,
            text="تعداد تکرار",
            font=("Tahoma", 10, "bold"),
            relief="groove",
            padx=10,
            pady=8
        ).grid(row=0, column=1, sticky="nsew")

        # اطلاعات مهارت‌ها
        for index, (reason, count) in enumerate(
            self.skill_gaps, start=1
        ):

            tk.Label(
                table,
                text=reason,
                font=("Tahoma", 10),
                relief="groove",
                padx=10,
                pady=6
            ).grid(row=index, column=0, sticky="nsew")

            tk.Label(
                table,
                text=str(count),
                font=("Tahoma", 10),
                relief="groove",
                padx=10,
                pady=6
            ).grid(row=index, column=1, sticky="nsew")
            
        table.grid_columnconfigure(0, weight=3)
        table.grid_columnconfigure(1, weight=1)

        self.create_skills_chart()

    def create_skills_chart(self):

        # انتخاب ۸ مهارت اول
        top_skills = self.skill_gaps[:10]

        if not top_skills:
            return

        names = [skill[0] for skill in top_skills]
        counts = [skill[1] for skill in top_skills]

        # ساخت نمودار
        figure = Figure(figsize=(8, 4), dpi=100)
        ax = figure.add_subplot(111)

        ax.barh(names[::-1], counts[::-1])

        ax.set_title("10 شکاف مهارتی مهم")
        ax.set_xlabel("تعداد تکرار")

        figure.tight_layout()

        # نمایش نمودار در Tkinter
        chart_canvas = FigureCanvasTkAgg(
            figure,
            master=self.content_frame
        )

        chart_canvas.draw()

        chart_canvas.get_tk_widget().pack(
            fill="x",
            padx=20,
            pady=15
        )


    def get_matched_companies(self):

        with sqlite3.connect(DB_PATH) as conn:

            rows = conn.execute("""
                SELECT
                    company_name,
                    website_url,
                    phone,
                    email,
                    address,
                    instagram_url,
                    telegram_url,
                    whatsapp_url,
                    bale_url,
                    linkedin_url
                FROM companies
                ORDER BY company_name
            """).fetchall()

        columns = [
            "وب‌سایت",
            "تلفن",
            "ایمیل",
            "آدرس",
            "اینستاگرام",
            "تلگرام",
            "واتساپ",
            "بله",
            "لینکدین"
        ]

        return [
            {
                "company_name": row[0],
                "details": [
                    (columns[i], value)
                    for i, value in enumerate(row[1:])
                    if value
                ]
            }
            for row in rows
        ]


    def create_companies_section(self):

        # بخش شرکت‌های قابل پیگیری
        companies_frame = tk.LabelFrame(
            self.content_frame,
            text="اطلاعات شرکت ها",
            font=("Tahoma", 12, "bold"),
            padx=15,
            pady=15
        )

        companies_frame.pack(
            fill="x",
            padx=20,
            pady=15
        )

        # نمایش شرکت‌ها
        for index, company in enumerate(self.companies):

            company_frame = tk.Frame(companies_frame)
            company_frame.pack(fill="x", pady=3)

            # بخش عنوان شرکت
            header = tk.Frame(
                company_frame,
                relief="groove",
                borderwidth=1,
                padx=10,
                pady=10
            )

            header.pack(fill="x")

            company_name = company["company_name"] or "شرکت بدون نام"

            title = tk.Label(
                header,
                text=company_name,
                font=("Tahoma", 10, "bold"),
                anchor="w",
                cursor="hand2"
            )

            title.pack(side="left", fill="x", expand=True)

            arrow = tk.Label(
                header,
                text="▼",
                font=("Tahoma", 9),
                cursor="hand2"
            )

            arrow.pack(side="right")

            # بخش اطلاعات شرکت
            details_frame = tk.Frame(
                company_frame,
                padx=15,
                pady=10,
                relief="groove",
                borderwidth=1
            )

            # نمایش اطلاعات موجود
            if company["details"]:

                for label, value in company["details"]:

                    row = tk.Frame(details_frame)
                    row.pack(fill="x", anchor="w", pady=3)

                    tk.Label(
                        row,
                        text=f"{label}:",
                        font=("Tahoma", 9, "bold"),
                        anchor="w"
                    ).pack(side="left")

                    value_label = tk.Label(
                        row,
                        text=value,
                        font=("Tahoma", 9),
                        anchor="w",
                        justify="left",
                        wraplength=550
                    )

                    value_label.pack(side="left", padx=8)

                    # لینک‌های قابل کلیک
                    if label in [
                        "وب‌سایت",
                        "اینستاگرام",
                        "تلگرام",
                        "واتساپ",
                        "بله",
                        "لینکدین"
                    ]:

                        value_label.config(
                            fg="blue",
                            cursor="hand2"
                        )

                        value_label.bind(
                            "<Button-1>",
                            lambda event, url=value: __import__("webbrowser").open(url)
                        )

            else:

                tk.Label(
                    details_frame,
                    text="اطلاعاتی برای این شرکت ثبت نشده است.",
                    font=("Tahoma", 9)
                ).pack(anchor="w")

            # باز و بسته کردن اطلاعات
            
            def toggle_details(event=None, frame=details_frame, arrow_label=arrow):

                if frame.winfo_manager():
                    frame.pack_forget()
                    arrow_label.config(text="▼")
                else:
                    frame.pack(fill="x", pady=2)
                    arrow_label.config(text="▲")


            header.bind("<Button-1>", toggle_details)
            title.bind("<Button-1>", toggle_details)
            arrow.bind("<Button-1>", toggle_details)
