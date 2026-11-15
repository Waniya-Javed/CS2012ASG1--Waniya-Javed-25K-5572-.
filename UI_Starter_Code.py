import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from backend import FinPayEngine, InvalidTransactionError


class FinPayApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.engine = FinPayEngine()
        self.selected_file = ""
        self.title("FinPay - Transaction Manager")
        self.geometry("800x600")

        # Configure a consistent style
        style = ttk.Style(self)
        style.theme_use('clam')

        # Container to hold all the screens (frames)
        container = tk.Frame(self)
        container.pack(side="top", fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        # Dictionary to keep track of the frames
        self.frames = {}

        # Initialize all three screens
        for F in (WelcomeScreen, UploadScreen, DashboardScreen):
            page_name = F.__name__
            frame = F(parent=container, controller=self)
            self.frames[page_name] = frame

            # Put all pages in the same location; the one on top will be visible.
            frame.grid(row=0, column=0, sticky="nsew")

        # Show the first screen
        self.show_frame("WelcomeScreen")

    def show_frame(self, page_name):
        """Brings the specified frame to the front."""
        frame = self.frames[page_name]
        frame.tkraise()


class WelcomeScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # Center content
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        lbl_title = ttk.Label(self, text="Welcome to FinPay", font=("Helvetica", 24, "bold"))
        lbl_title.grid(row=1, column=0, pady=10)

        lbl_subtitle = ttk.Label(self, text="Internal Finance Department Portal", font=("Helvetica", 14))
        lbl_subtitle.grid(row=2, column=0, pady=10)

        btn_start = ttk.Button(self, text="Get Started", command=lambda: controller.show_frame("UploadScreen"))
        btn_start.grid(row=3, column=0, sticky="n", pady=20)


class UploadScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # Center content
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        lbl_header = ttk.Label(self, text="Load Transaction Data", font=("Helvetica", 18, "bold"))
        lbl_header.grid(row=0, column=0, pady=20, sticky="s")

        # Upload Box Area
        upload_frame = ttk.LabelFrame(self, text="File Upload", padding=40)
        upload_frame.grid(row=1, column=0, pady=20)

        lbl_info = ttk.Label(upload_frame, text="Browse to select a file.\nSupported formats: .csv, .json only.")
        lbl_info.pack(pady=10)

        self.lbl_filename = ttk.Label(upload_frame, text="No file selected", foreground="gray")
        self.lbl_filename.pack(pady=5)

        btn_browse = ttk.Button(upload_frame, text="Browse File", command=self.browse_file)
        btn_browse.pack(pady=10)

        # Navigation
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=2, column=0, pady=20)

        btn_back = ttk.Button(btn_frame, text="Back", command=lambda: controller.show_frame("WelcomeScreen"))
        btn_back.grid(row=0, column=0, padx=10)

        # In a real app, this should only enable after a file is selected
        self.btn_load = ttk.Button(btn_frame, text="Load Data",
                                   command=self.load_data)
        self.btn_load.grid(row=0, column=1, padx=10)

    def browse_file(self):
        filename = filedialog.askopenfilename(
            title="Select Transaction File",
            filetypes=(("CSV Files", "*.csv"), ("JSON Files", "*.json"), ("All Files", "*.*"))
        )
        if filename:
            self.controller.selected_file = filename
            self.lbl_filename.config(text=Path(filename).name)


    def load_data(self):
        if not self.controller.selected_file:
            messagebox.showwarning("No file", "Please select a CSV or JSON file first.")
            return
        try:
            count = self.controller.engine.load_file(self.controller.selected_file)
        except (OSError, ValueError, InvalidTransactionError) as error:
            messagebox.showerror("Error", str(error))
            return
        self.controller.frames["DashboardScreen"].refresh()
        self.controller.show_frame("DashboardScreen")
        messagebox.showinfo("Loaded", f"{count} valid transactions loaded")


class DashboardScreen(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        # Top Bar (Filters)
        filter_frame = ttk.Frame(self, padding=10)
        filter_frame.pack(side="top", fill="x")

        ttk.Label(filter_frame, text="Filter by:").pack(side="left", padx=5)

        # Date Filter
        ttk.Label(filter_frame, text="Date:").pack(side="left", padx=5)
        self.cb_date = ttk.Combobox(filter_frame, values=["All", "2026-10-19", "2026-10-18"], state="readonly",
                                    width=12)
        self.cb_date.current(0)
        self.cb_date.pack(side="left", padx=5)

        # Type Filter
        ttk.Label(filter_frame, text="Type:").pack(side="left", padx=5)
        self.cb_type = ttk.Combobox(filter_frame, values=["All", "Credit", "Debit"], state="readonly", width=10)
        self.cb_type.current(0)
        self.cb_type.pack(side="left", padx=5)

        ttk.Button(filter_frame, text="Apply Filters", command=self.apply_filters).pack(side="left", padx=15)
        ttk.Button(filter_frame, text="Clear Filters", command=self.revert_filters).pack(side="left", padx=5)
        ttk.Button(filter_frame, text="Back to Upload", command=lambda: controller.show_frame("UploadScreen")).pack(
            side="right", padx=5)

        # Extra required filters (city and time), kept on another row to fit 800px.
        extra_filters = ttk.Frame(self, padding=5)
        extra_filters.pack(side="top", fill="x")
        ttk.Label(extra_filters, text="City:").pack(side="left", padx=5)
        self.cb_city = ttk.Combobox(extra_filters, values=["All"], state="readonly", width=16)
        self.cb_city.set("All")
        self.cb_city.pack(side="left", padx=5)
        ttk.Label(extra_filters, text="Time:").pack(side="left", padx=5)
        self.cb_time = ttk.Combobox(extra_filters, values=["All"], state="readonly", width=12)
        self.cb_time.set("All")
        self.cb_time.pack(side="left", padx=5)
        ttk.Button(extra_filters, text="Revert Last Filter", command=self.revert_filters).pack(side="left", padx=15)

        # Main Content Area (Treeview)
        columns = ("City", "Date", "Time", "Type", "Amount")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=15)

        # Define headings and column widths
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="center")

        self.tree.pack(side="top", fill="both", expand=True, padx=10, pady=10)

        # Add scrollbar to Treeview
        scrollbar = ttk.Scrollbar(self.tree, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.pack(side="right", fill="y")

        # Bottom Bar
        bottom_frame = ttk.Frame(self, padding=10)
        bottom_frame.pack(side="bottom", fill="x")

        self.lbl_total = ttk.Label(bottom_frame, text="Total Records Loaded: 0")
        self.lbl_total.pack(side="left")
        ttk.Button(bottom_frame, text="Export CSV", command=self.export_csv).pack(side="right")

        # The table will be filled with actual transactions after Load Data.

    def refresh(self):
        engine = self.controller.engine
        self.cb_city["values"] = ["All"] + sorted(engine.unique_cities)
        self.cb_date["values"] = ["All"] + sorted(engine.unique_dates)
        self.cb_time["values"] = ["All"] + sorted({t.time for t in engine.transactions})
        self.cb_type["values"] = ["All", "Credit", "Debit"]
        self.show_transactions()

    def show_transactions(self):
        engine = self.controller.engine
        city, date, time, kind = engine.filters
        self.cb_city.set(city)
        self.cb_date.set(date)
        self.cb_time.set(time)
        self.cb_type.set(kind)
        for row_id in self.tree.get_children():
            self.tree.delete(row_id)
        for t in engine.filtered:
            kind = "Credit" if t.get_net_impact() > 0 else "Debit"
            amount = f"Rs. {t.amount:,.2f}"
            if kind == "Debit":
                amount = "- " + amount
            else:
                amount = "+ " + amount
            self.tree.insert("", tk.END, values=(t.city, t.date, t.time, kind, amount))
        self.lbl_total.config(text=f"Showing {len(engine.filtered)} / {len(engine.transactions)} records")

    def apply_filters(self):
        self.controller.engine.apply_filters(
            self.cb_city.get(), self.cb_date.get(), self.cb_time.get(), self.cb_type.get()
        )
        self.show_transactions()

    def revert_filters(self):
        self.controller.engine.revert_last_filter()
        self.show_transactions()

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            title="Save filtered transactions", defaultextension=".csv",
            initialfile="exported_transactions.csv",
            filetypes=(("CSV Files", "*.csv"),)
        )
        if path:
            try:
                self.controller.engine.export_file(path)
                messagebox.showinfo("Export successful", "CSV and audit_log.txt saved.")
            except OSError as error:
                messagebox.showerror("Export error", str(error))


if __name__ == "__main__":
    app = FinPayApp()
    app.mainloop()