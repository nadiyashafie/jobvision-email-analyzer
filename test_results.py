import tkinter as tk
from gui.results_view import ResultsView

root = tk.Tk()

root.title("JobVision - Preview")
root.geometry("800x600")

ResultsView(root)

root.mainloop()