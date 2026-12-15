import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque
import psutil
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from modules.system_monitor import snapshot, process_rows
from ui.theme import *

REFRESH_MS = 2000
HISTORY = 60

class TaskManagerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Task Manager")
        self.geometry("1280x790")
        self.minsize(980, 620)
        self.configure(bg=BG)
        self.process_cache = {}
        self.sort_col, self.sort_reverse = "cpu", True
        self.search_var = tk.StringVar()
        self.net_previous = psutil.net_io_counters()
        self.disk_previous = psutil.disk_io_counters()
        self.history = {name: deque([0.0] * HISTORY, maxlen=HISTORY)
                        for name in ("CPU", "Memory", "Disk", "Network", "GPU")}
        self.selected_metric = "CPU"
        self.metric_values = {name: 0.0 for name in self.history}
        self.metric_text = {name: "--" for name in self.history}
        self.gpu_available = None
        self._configure_style()
        self._build_shell()
        for proc in psutil.process_iter():
            try: proc.cpu_percent(None)
            except psutil.Error: pass
        self.refresh()

    def _configure_style(self):
        s = ttk.Style(self); s.theme_use("clam")
        s.configure(".", background=BG, foreground=FG, fieldbackground=PANEL)
        s.configure("Treeview", background="#171717", foreground=FG,
                    fieldbackground="#171717", rowheight=30, borderwidth=0)
        s.configure("Treeview.Heading", background=PANEL_ALT, foreground=FG, relief="flat")
        s.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#08111f")])
        s.configure("TButton", background=PANEL_ALT, foreground=FG, padding=(9, 5))
        s.map("TButton", background=[("active", ACCENT)])
        s.configure("TEntry", fieldbackground=PANEL, foreground=FG)
        s.configure("Vertical.TScrollbar", background=PANEL_ALT, troughcolor=BG,
                    bordercolor=BG, arrowcolor=FG)

    def _build_shell(self):
        # Top title bar, styled to resemble the Windows Task Manager chrome.
        titlebar = tk.Frame(self, bg="#1a242d", height=52)
        titlebar.pack(fill="x"); titlebar.pack_propagate(False)
        tk.Label(titlebar, text="☰", bg="#1a242d", fg=FG,
                 font=("Segoe UI Symbol", 16)).pack(side="left", padx=(18, 20))
        tk.Label(titlebar, text="📊  Task Manager", bg="#1a242d", fg=FG,
                 font=("Segoe UI", 11)).pack(side="left")
        self.header_status = tk.Label(titlebar, text="Live monitoring", bg="#1a242d",
                                      fg=MUTED, font=("Segoe UI", 9))
        self.header_status.pack(side="right", padx=20)

        shell = tk.Frame(self, bg=BG); shell.pack(fill="both", expand=True)
        self.sidebar = tk.Frame(shell, bg="#1a242d", width=265)
        self.sidebar.pack(side="left", fill="y"); self.sidebar.pack_propagate(False)
        self.content = tk.Frame(shell, bg="#111111")
        self.content.pack(side="left", fill="both", expand=True)

        self.nav_buttons = {}
        navigation = [("▦", "Processes"), ("⌁", "Performance"), ("◷", "App history"),
                     ("↗", "Startup apps"), ("♙", "Users"), ("☷", "Details"), ("⚙", "Services")]
        for icon, name in navigation:
            btn = tk.Button(self.sidebar, text=f"  {icon}    {name}", anchor="w",
                            font=("Segoe UI", 11), bg="#1a242d", fg=FG,
                            activebackground="#29333d", activeforeground=FG,
                            relief="flat", bd=0, padx=12, pady=12,
                            command=lambda n=name: self.show_page(n))
            btn.pack(fill="x", padx=5, pady=2)
            self.nav_buttons[name] = btn
        tk.Button(self.sidebar, text="  ⚙    Settings", anchor="w", font=("Segoe UI", 11),
                  bg="#1a242d", fg=FG, activebackground="#29333d", relief="flat",
                  padx=12, pady=12, command=lambda: self.show_page("Settings")).pack(side="bottom", fill="x", padx=5, pady=8)

        self.page_titlebar = tk.Frame(self.content, bg="#222a32", height=56)
        self.page_titlebar.pack(fill="x"); self.page_titlebar.pack_propagate(False)
        self.page_heading = tk.Label(self.page_titlebar, text="Processes", bg="#222a32", fg=FG,
                                     font=("Segoe UI", 12, "bold"))
        self.page_heading.pack(side="left", padx=18)
        ttk.Button(self.page_titlebar, text="＋  Run new task", command=self.run_new_task).pack(side="right", padx=12, pady=8)
        tk.Label(self.page_titlebar, text="•••", bg="#222a32", fg=FG,
                 font=("Segoe UI", 15)).pack(side="right", padx=8)

        self.page_host = tk.Frame(self.content, bg="#111111")
        self.page_host.pack(fill="both", expand=True)
        self.process_page = tk.Frame(self.page_host, bg="#111111")
        self.performance_page = tk.Frame(self.page_host, bg="#111111")
        self.placeholder_page = tk.Frame(self.page_host, bg="#111111")
        self._build_process_page(); self._build_performance_page()
        self.show_page("Performance")

    def show_page(self, name):
        self.page_heading.config(text=name)
        for child in (self.process_page, self.performance_page, self.placeholder_page): child.pack_forget()
        for key, button in self.nav_buttons.items():
            button.config(bg="#29333d" if key == name else "#1a242d")
        if name == "Processes":
            self.process_page.pack(fill="both", expand=True)
        elif name == "Performance":
            self.performance_page.pack(fill="both", expand=True)
        else:
            self.placeholder_page.pack(fill="both", expand=True)
            for w in self.placeholder_page.winfo_children(): w.destroy()
            tk.Label(self.placeholder_page, text=name, bg="#111111", fg=FG,
                     font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=24, pady=(24, 8))
            tk.Label(self.placeholder_page, text="This section is planned for a future version.",
                     bg="#111111", fg=MUTED, font=("Segoe UI", 11)).pack(anchor="w", padx=24)

    def _build_process_page(self):
        toolbar = tk.Frame(self.process_page, bg="#111111"); toolbar.pack(fill="x", padx=16, pady=12)
        tk.Label(toolbar, text="Search", bg="#111111", fg=FG).pack(side="left")
        ttk.Entry(toolbar, textvariable=self.search_var, width=32).pack(side="left", padx=10)
        self.search_var.trace_add("write", lambda *_: self.update_process_table())
        ttk.Button(toolbar, text="End task", command=self.end_task).pack(side="right")
        ttk.Button(toolbar, text="Resume", command=lambda: self.process_action("resume")).pack(side="right", padx=5)
        ttk.Button(toolbar, text="Suspend", command=lambda: self.process_action("suspend")).pack(side="right", padx=5)
        cols = ("name", "pid", "cpu", "memory", "status", "user")
        self.tree = ttk.Treeview(self.process_page, columns=cols, show="headings")
        headings = {"name": ("Name", 270), "pid": ("PID", 75), "cpu": ("CPU %", 90),
                    "memory": ("Memory (MB)", 120), "status": ("Status", 100), "user": ("User", 180)}
        for col in cols:
            title, width = headings[col]
            self.tree.heading(col, text=title, command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=width, anchor="w" if col in ("name", "status", "user") else "e")
        sb = ttk.Scrollbar(self.process_page, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set); sb.pack(side="right", fill="y", padx=(0, 10), pady=10)
        self.tree.pack(fill="both", expand=True, padx=(16, 0), pady=(0, 8))
        self.tree.bind("<Delete>", lambda _e: self.end_task()); self.tree.bind("<Button-3>", self._context_menu)
        self.context_menu = tk.Menu(self, tearoff=0, bg=PANEL, fg=FG)
        self.context_menu.add_command(label="End task", command=self.end_task)
        self.context_menu.add_command(label="Suspend", command=lambda: self.process_action("suspend"))
        self.context_menu.add_command(label="Resume", command=lambda: self.process_action("resume"))
        self.process_count = tk.Label(self.process_page, text="", bg="#111111", fg=MUTED, anchor="w")
        self.process_count.pack(fill="x", padx=16, pady=6)

    def _build_performance_page(self):
        # Windows-like resource rail and large selected resource graph.
        self.perf_body = tk.Frame(self.performance_page, bg="#111111")
        self.perf_body.pack(fill="both", expand=True)
        self.resource_rail = tk.Frame(self.perf_body, bg="#171717", width=235)
        self.resource_rail.pack(side="left", fill="y", padx=(0, 14)); self.resource_rail.pack_propagate(False)
        self.resource_cards = {}
        resources = [("CPU", ACCENT), ("Memory", PURPLE), ("Disk", GREEN), ("Network", PINK), ("GPU", "#c39cff")]
        for name, color in resources:
            card = tk.Frame(self.resource_rail, bg="#262626", padx=10, pady=10, cursor="hand2")
            card.pack(fill="x", padx=8, pady=5)
            mini = tk.Canvas(card, width=64, height=45, bg="#303030", highlightthickness=0)
            mini.pack(side="left", padx=(0, 10))
            mini.create_line(0, 34, 64, 34, fill="#4a4a4a")
            title = tk.Label(card, text=name, bg="#262626", fg=FG, font=("Segoe UI", 12))
            title.pack(anchor="w")
            value = tk.Label(card, text="--", bg="#262626", fg=FG, font=("Segoe UI", 9))
            value.pack(anchor="w")
            self.resource_cards[name] = (card, mini, title, value, color)
            for widget in (card, mini, title, value):
                widget.bind("<Button-1>", lambda _e, n=name: self.select_metric(n))
        self.graph_area = tk.Frame(self.perf_body, bg="#111111")
        self.graph_area.pack(side="left", fill="both", expand=True, padx=(4, 22), pady=16)
        graph_header = tk.Frame(self.graph_area, bg="#111111"); graph_header.pack(fill="x")
        self.graph_title = tk.Label(graph_header, text="CPU", bg="#111111", fg=FG,
                                   font=("Segoe UI", 25))
        self.graph_title.pack(side="left")
        self.graph_subtitle = tk.Label(graph_header, text="System utilization", bg="#111111", fg=MUTED,
                                       font=("Segoe UI", 11))
        self.graph_subtitle.pack(side="right", padx=8)
        self.figure = Figure(figsize=(8.5, 4.5), dpi=100, facecolor="#111111")
        self.ax = self.figure.add_subplot(111); self.figure.subplots_adjust(left=0.07, right=0.99, top=0.94, bottom=0.12)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.graph_area)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, pady=(14, 12))
        self.details = tk.Frame(self.graph_area, bg="#111111"); self.details.pack(fill="x", pady=(0, 10))
        self.details_text = tk.Label(self.details, text="", bg="#111111", fg=FG,
                                    justify="left", anchor="nw", font=("Segoe UI", 11))
        self.details_text.pack(fill="x")
        self.select_metric("CPU")

    def select_metric(self, name):
        self.selected_metric = name
        for metric, (card, _mini, _title, _value, _color) in self.resource_cards.items():
            card.config(bg="#303030" if metric == name else "#262626")
            for child in card.winfo_children():
                if isinstance(child, tk.Label): child.config(bg="#303030" if metric == name else "#262626")
        self.graph_title.config(text=name)
        self._draw_selected_graph()

    def _draw_selected_graph(self):
        name = self.selected_metric
        color = self.resource_cards[name][4]
        unit = "%" if name in ("CPU", "Memory", "GPU") else "MB/s"
        self.ax.clear(); self.ax.set_facecolor("#171717")
        data = list(self.history[name])
        self.ax.fill_between(range(len(data)), data, color=color, alpha=0.65)
        self.ax.plot(data, color=color, linewidth=1.5)
        self.ax.set_xlim(0, HISTORY - 1)
        if unit == "%": self.ax.set_ylim(0, 100)
        self.ax.set_title(f"{unit} utilization", color="#c7c7c7", loc="left", fontsize=10)
        self.ax.tick_params(colors="#9b9b9b", labelsize=8)
        self.ax.grid(True, color="#333333", linewidth=0.6)
        for spine in self.ax.spines.values(): spine.set_color("#333333")
        self.canvas.draw_idle()
        self._update_details()

    def _update_details(self):
        n = self.selected_metric; text = self.metric_text.get(n, "--")
        cpu_info = f"\nLogical processors: {psutil.cpu_count() or 1}\nProcesses: {len(psutil.pids())}\nUptime: {self._uptime()}" if n == "CPU" else ""
        mem = psutil.virtual_memory()
        mem_info = f"\nMemory used: {mem.used / (1024**3):.1f} GB\nTotal memory: {mem.total / (1024**3):.1f} GB" if n == "Memory" else ""
        self.details_text.config(text=f"{n}   {text}{cpu_info}{mem_info}")

    @staticmethod
    def _uptime():
        seconds = int(max(0, __import__('time').time() - psutil.boot_time()))
        days, seconds = divmod(seconds, 86400); hours, seconds = divmod(seconds, 3600); minutes, seconds = divmod(seconds, 60)
        return f"{days}d {hours:02}:{minutes:02}:{seconds:02}"

    def sort_by(self, column):
        self.sort_reverse = not self.sort_reverse if column == self.sort_col else column in ("cpu", "memory", "pid")
        self.sort_col = column; self.update_process_table()

    def update_process_table(self):
        rows = process_rows(self.process_cache); q = self.search_var.get().strip().lower()
        if q: rows = [r for r in rows if q in r["name"].lower() or q in str(r["pid"]) or q in r["user"].lower()]
        col = self.sort_col
        rows.sort(key=lambda r: r[col].lower() if isinstance(r[col], str) else r[col], reverse=self.sort_reverse)
        selected_pid = None
        selection = self.tree.selection()
        if selection:
            try: selected_pid = int(self.tree.item(selection[0], "values")[1])
            except (IndexError, ValueError): pass
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            iid = self.tree.insert("", "end", values=(row["name"], row["pid"], f'{row["cpu"]:.1f}', f'{row["memory"]:.1f}', row["status"], row["user"]))
            if selected_pid == row["pid"]: self.tree.selection_set(iid)
        self.process_count.config(text=f"{len(rows)} processes")

    def _selected_process(self):
        sel = self.tree.selection()
        if not sel: messagebox.showinfo("Select process", "Please select a process first."); return None
        try: return self.process_cache.get(int(self.tree.item(sel[0], "values")[1]))
        except (IndexError, ValueError): return None

    def end_task(self):
        p = self._selected_process()
        if p is None: return
        try:
            if messagebox.askyesno("End task", f"Terminate '{p.name()}' (PID {p.pid})?"): p.terminate()
        except psutil.AccessDenied: messagebox.showerror("Permission denied", "Insufficient permissions to terminate this process.")
        except psutil.Error as e: messagebox.showerror("Process error", str(e))

    def process_action(self, action):
        p = self._selected_process()
        if p is None: return
        try: p.suspend() if action == "suspend" else p.resume()
        except psutil.AccessDenied: messagebox.showerror("Permission denied", "Insufficient permissions to manage this process.")
        except psutil.Error as e: messagebox.showerror("Process error", str(e))

    def _context_menu(self, event):
        row = self.tree.identify_row(event.y)
        if row: self.tree.selection_set(row); self.context_menu.tk_popup(event.x_root, event.y_root)

    def run_new_task(self):
        win = tk.Toplevel(self); win.title("Run new task"); win.configure(bg=BG); win.resizable(False, False)
        tk.Label(win, text="Enter a command to run:", bg=BG, fg=FG).pack(anchor="w", padx=14, pady=(14, 6))
        command = tk.StringVar(); entry = ttk.Entry(win, textvariable=command, width=42); entry.pack(padx=14, pady=4); entry.focus_set()
        def launch():
            import shlex, subprocess
            try: subprocess.Popen(shlex.split(command.get())); win.destroy()
            except Exception as e: messagebox.showerror("Run task failed", str(e), parent=win)
        ttk.Button(win, text="Run", command=launch).pack(anchor="e", padx=14, pady=12)

    def update_performance(self):
        current = snapshot(self.net_previous, self.disk_previous, interval=REFRESH_MS / 1000)
        self.net_previous, self.disk_previous = current["net_counters"], current["disk_counters"]
        gpu = current["gpu"]
        values = {"CPU": (current["cpu"], f'{current["cpu"]:.0f}%'),
                  "Memory": (current["memory"], f'{current["memory"]:.0f}% · {current["memory_used_gb"]:.1f}/{current["memory_total_gb"]:.1f} GB'),
                  "Disk": (current["disk_mbps"], f'{current["disk_mbps"]:.2f} MB/s'),
                  "Network": (current["network_mbps"], f'{current["network_mbps"]:.2f} MB/s'),
                  "GPU": (gpu or 0.0, f'{gpu:.0f}%' if gpu is not None else "Unavailable")}
        for name, (val, text) in values.items():
            self.history[name].append(val); self.metric_values[name] = val; self.metric_text[name] = text
            card, mini, _title, value_label, color = self.resource_cards[name]
            value_label.config(text=text)
            mini.delete("all"); mini.create_line(0, 34, 64, 34, fill="#4a4a4a")
            data = list(self.history[name]); points=[]
            for i, v in enumerate(data): points.extend([i * 63 / (HISTORY-1), 42 - min(100, max(0, v)) * 0.38])
            if len(points) >= 4: mini.create_line(points, fill=color, width=1.4)
        self._draw_selected_graph()

    def refresh(self):
        try:
            self.update_process_table(); self.update_performance()
            self.header_status.config(text="Live · refreshed every 2 seconds")
        except Exception as exc:
            self.header_status.config(text=f"Monitoring issue: {exc}")
        self.after(REFRESH_MS, self.refresh)
