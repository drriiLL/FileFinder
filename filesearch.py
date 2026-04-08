

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading
import subprocess

# ══════════════════════════════════════════════════════════════════════════════
# PALETTE  — pure black base
# ══════════════════════════════════════════════════════════════════════════════
BG        = "#000000"
SURFACE   = "#0d0d0d"
SURFACE2  = "#111111"
SURFACE3  = "#0a0a0a"
BORDER    = "#2a2a2a"
ACCENT    = "#ffffff"
ACCENT_DIM= "#52524e"
RED       = "#ff3b3b"
TEXT      = "#f0f0f0"
TEXT2     = "#888888"
TEXT3     = "#3a3a3a"
SEL_BG    = "#1e1e00"
SEL_FG    = "#f9f9f9"

# Consolas everywhere — crisp, monospaced, no blur
F_TITLE  = ("Consolas", 14, "bold")
F_LABEL  = ("Consolas", 10)
F_SMALL  = ("Consolas",  9)
F_ENTRY  = ("Consolas", 12)
F_LIST   = ("Consolas", 10)
F_BTN    = ("Consolas", 10, "bold")
F_COUNT  = ("Consolas", 11, "bold")


def _btn(parent, text, cmd, bg=SURFACE, fg=TEXT, abg=BORDER, **kw):
    return tk.Button(
        parent, text=text, command=cmd,
        bg=bg, fg=fg, activebackground=abg, activeforeground=fg,
        relief="flat", bd=0, cursor="hand2", font=F_BTN, **kw
    )


# ══════════════════════════════════════════════════════════════════════════════
class FileSearchApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("FileFinder")
        self.geometry("1100x700")
        self.minsize(820, 520)
        self.configure(bg=BG)
        self.resizable(True, True)

        self._paths: list = []          # row index → full path
        self._search_thread   = None
        self._stop_flag       = threading.Event()
        self._result_count    = 0

        self._custom_dir      = tk.StringVar(value=r"C:\Users")
        self._scope           = tk.StringVar(value="users")
        self._ext_pdf         = tk.BooleanVar(value=False)
        self._ext_docx        = tk.BooleanVar(value=False)
        self._ext_py          = tk.BooleanVar(value=False)
        self._ext_all         = tk.BooleanVar(value=True)
        self._custom_ext_on   = tk.BooleanVar(value=False)
        self._custom_ext_val  = tk.StringVar(value="")
        self._exact_mode      = tk.BooleanVar(value=False)
        self._folder_mode     = tk.BooleanVar(value=False)
        self._ext_only_on     = tk.BooleanVar(value=False)
        self._ext_only_val    = tk.StringVar(value="")

        self._build_ui()
        self._ttk_styles()

    # ══════════════════════════════════════════════════════════════════════════
    def _build_ui(self):
        # ── header ────────────────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=BG, height=50)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr, text="FILE", bg=BG, fg=ACCENT,
                 font=("Consolas", 16, "bold")).pack(side="left", padx=(18, 0), pady=10)
        tk.Label(hdr, text="FINDER", bg=BG, fg=TEXT,
                 font=("Consolas", 16, "bold")).pack(side="left", pady=10)
    

        tk.Frame(self, bg=ACCENT, height=1).pack(fill="x")

        # ── body ──────────────────────────────────────────────────────────────
        body = tk.Frame(self, bg=BG)
        body.pack(fill="both", expand=True, padx=16, pady=12)

        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)

        right = tk.Frame(body, bg=SURFACE, highlightthickness=1,
                         highlightbackground=BORDER, width=224)
        right.pack(side="right", fill="y", padx=(14, 0))
        right.pack_propagate(False)
        self._build_right_panel(right)

        # ── search bar ────────────────────────────────────────────────────────
        sbar = tk.Frame(left, bg=SURFACE, highlightthickness=1,
                        highlightbackground=BORDER)
        sbar.pack(fill="x", pady=(0, 8))

        tk.Label(sbar, text=" >_", bg=SURFACE, fg=ACCENT,
                 font=("Consolas", 13, "bold")).pack(side="left", padx=(12, 0), pady=8)

        self._search_var = tk.StringVar()
        self._entry = tk.Entry(
            sbar, textvariable=self._search_var,
            font=F_ENTRY, bg=SURFACE, fg=TEXT,
            insertbackground=ACCENT, relief="flat", bd=0,
            highlightthickness=0,
            selectbackground=ACCENT_DIM, selectforeground=TEXT
        )
        self._entry.pack(side="left", fill="x", expand=True, ipady=10, padx=10)
        self._entry.bind("<Return>", lambda e: self._start_search())
        self._entry.focus_set()

        self._btn_go = _btn(sbar, "  НАЙТИ  ", self._start_search,
                            bg=ACCENT, fg="#000000", abg="#ffffff", padx=6, pady=6)
        self._btn_go.pack(side="right", padx=6, pady=6)

        self._btn_stop = _btn(sbar, "  СТОП  ", self._stop_search,
                              bg=RED, fg=TEXT, abg="#cc2222",
                              padx=6, pady=6, state="disabled")
        self._btn_stop.pack(side="right", pady=6)

        # ── exact mode + folder mode row ─────────────────────────────────────
        exact_row = tk.Frame(left, bg=BG)
        exact_row.pack(fill="x", pady=(0, 4))

        self._exact_cb = tk.Checkbutton(
            exact_row,
            text="  ⊛  ТОЧНЫЙ ПОИСК",
            variable=self._exact_mode,
            bg=BG, fg=ACCENT,
            selectcolor="#161600",
            activebackground=BG, activeforeground=ACCENT,
            font=("Consolas", 10, "bold"),
            cursor="hand2", highlightthickness=0, bd=0
        )
        self._exact_cb.pack(side="left")

        tk.Label(exact_row, text="   |   ", bg=BG, fg=TEXT3,
                 font=F_LABEL).pack(side="left")

        self._folder_cb = tk.Checkbutton(
            exact_row,
            text="  📁  ИСКАТЬ ПАПКИ",
            variable=self._folder_mode,
            command=self._on_folder_mode_toggle,
            bg=BG, fg=TEXT,
            selectcolor="#001616",
            activebackground=BG, activeforeground="#4d5453",
            font=("Consolas", 10, "bold"),
            cursor="hand2", highlightthickness=0, bd=0
        )
        self._folder_cb.pack(side="left")

        # ── scope row ─────────────────────────────────────────────────────────
        scope_row = tk.Frame(left, bg=BG)
        scope_row.pack(fill="x", pady=(2, 8))

        tk.Label(scope_row, text="Область:", bg=BG, fg=TEXT2,
                 font=F_LABEL).pack(side="left")

        for val, lbl in [("users", r"C:\Users"), ("full", "весь ПК"), ("custom", "папка...")]:
            tk.Radiobutton(
                scope_row, text=f"  {lbl}",
                variable=self._scope, value=val,
                command=self._on_scope_change,
                bg=BG, fg=TEXT, selectcolor="#161600",
                activebackground=BG, activeforeground=ACCENT,
                font=F_LABEL, cursor="hand2",
                highlightthickness=0, bd=0
            ).pack(side="left", padx=(10, 0))

        self._dir_btn = _btn(scope_row, " 📁 ", self._choose_dir,
                             bg=SURFACE, state="disabled", padx=4)
        self._dir_btn.pack(side="left", padx=(10, 0))

        tk.Label(scope_row, textvariable=self._custom_dir,
                 bg=BG, fg=TEXT3, font=F_SMALL).pack(side="left", padx=(4, 0))

        # ── status bar ────────────────────────────────────────────────────────
        srow = tk.Frame(left, bg=SURFACE, highlightthickness=1,
                        highlightbackground=BORDER, height=26)
        srow.pack(fill="x", pady=(0, 4))
        srow.pack_propagate(False)

        self._status_var = tk.StringVar(value="готов к поиску")
        tk.Label(srow, textvariable=self._status_var,
                 bg=SURFACE, fg=TEXT2, font=F_SMALL,
                 anchor="w").pack(side="left", fill="both", expand=True, padx=10)

        self._count_var = tk.StringVar(value="")
        tk.Label(srow, textvariable=self._count_var,
                 bg=SURFACE, fg=ACCENT, font=F_COUNT,
                 anchor="e").pack(side="right", padx=12)

        self._pbar = ttk.Progressbar(left, mode="indeterminate")
        self._pbar.pack(fill="x", pady=(0, 6))

        # ── results ───────────────────────────────────────────────────────────
        lst_wrap = tk.Frame(left, bg=BORDER, bd=0)
        lst_wrap.pack(fill="both", expand=True)

        vscroll = tk.Scrollbar(lst_wrap, orient="vertical",
                               bg=SURFACE2, troughcolor=BG,
                               activebackground=BORDER, width=12,
                               relief="flat", bd=0)
        vscroll.pack(side="right", fill="y")

        hscroll = tk.Scrollbar(lst_wrap, orient="horizontal",
                               bg=SURFACE2, troughcolor=BG,
                               activebackground=BORDER, width=10,
                               relief="flat", bd=0)
        hscroll.pack(side="bottom", fill="x")

        self._listbox = tk.Listbox(
            lst_wrap,
            bg=SURFACE2, fg=TEXT,
            font=F_LIST,
            selectbackground=SEL_BG,
            selectforeground=SEL_FG,
            activestyle="none",
            relief="flat", bd=0, highlightthickness=0,
            yscrollcommand=vscroll.set,
            xscrollcommand=hscroll.set,
            cursor="hand2"
        )
        self._listbox.pack(side="left", fill="both", expand=True)
        vscroll.config(command=self._listbox.yview)
        hscroll.config(command=self._listbox.xview)

        self._listbox.bind("<Double-Button-1>", self._open_selected)
        self._listbox.bind("<Return>",          self._open_selected)

        tk.Label(left,
                 text="двойной клик / Enter  →  открыть в Проводнике",
                 bg=BG, fg=TEXT3, font=F_SMALL).pack(anchor="w", pady=(4, 0))

    # ── right panel ───────────────────────────────────────────────────────────

    def _build_right_panel(self, p):
        def _sect(text):
            tk.Frame(p, bg=BORDER, height=1).pack(fill="x", padx=8, pady=(12, 4))
            tk.Label(p, text=text, bg=SURFACE, fg=TEXT3,
                     font=("Consolas", 9, "bold")).pack(anchor="w", padx=12, pady=(0, 4))

        tk.Label(p, text="ФИЛЬТРЫ", bg=SURFACE, fg=ACCENT,
                 font=("Consolas", 12, "bold")).pack(anchor="w", padx=12, pady=(14, 0))

        _sect("ТИП ФАЙЛА")

        self._ext_widgets = []
        for key, label, var in [
            ("pdf",  "  PDF  (.pdf)",  self._ext_pdf),
            ("docx", "  Word (.docx)", self._ext_docx),
            ("py",   "  Python (.py)", self._ext_py),
            ("all",  "  Все файлы",    self._ext_all),
        ]:
            cb = tk.Checkbutton(
                p, text=label, variable=var,
                command=lambda k=key: self._on_ext_toggle(k),
                bg=SURFACE, fg=TEXT, selectcolor="#161600",
                activebackground=SURFACE, activeforeground=ACCENT,
                font=F_LABEL, cursor="hand2",
                highlightthickness=0, bd=0
            )
            cb.pack(anchor="w", padx=12, pady=2)
            self._ext_widgets.append(cb)

        _sect("СВОЁ РАСШИРЕНИЕ")

        cust_row = tk.Frame(p, bg=SURFACE)
        cust_row.pack(fill="x", padx=10, pady=2)
        tk.Checkbutton(
            cust_row, text=" включить", variable=self._custom_ext_on,
            bg=SURFACE, fg=TEXT, selectcolor=BG,
            activebackground=SURFACE, activeforeground=ACCENT,
            font=F_LABEL, cursor="hand2",
            highlightthickness=0, bd=0
        ).pack(side="left")

        self._cust_entry = tk.Entry(
            cust_row, textvariable=self._custom_ext_val,
            font=F_LIST, bg="#050505", fg=TEXT,
            insertbackground=ACCENT, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER,
            width=11
        )
        self._cust_entry.pack(side="left", ipady=5, padx=(6, 0))

        tk.Label(p, text="  без точки, напр: txt", bg=SURFACE,
                 fg=TEXT3, font=("Consolas", 8)).pack(anchor="w", padx=10)

        _sect("ПОИСК ТОЛЬКО ПО РАСШ.")

        ext_only_row = tk.Frame(p, bg=SURFACE)
        ext_only_row.pack(fill="x", padx=10, pady=2)
        tk.Checkbutton(
            ext_only_row, text=" все файлы с расш.:",
            variable=self._ext_only_on,
            command=self._on_ext_only_toggle,
            bg=SURFACE, fg=TEXT, selectcolor=BG,
            activebackground=SURFACE, activeforeground=ACCENT,
            font=F_LABEL, cursor="hand2",
            highlightthickness=0, bd=0
        ).pack(side="left")

        self._ext_only_entry = tk.Entry(
            ext_only_row, textvariable=self._ext_only_val,
            font=F_LIST, bg="#050505", fg=TEXT,
            insertbackground=ACCENT, relief="flat", bd=0,
            highlightthickness=1, highlightbackground=BORDER,
            width=7
        )
        self._ext_only_entry.pack(side="left", ipady=5, padx=(6, 0))

        tk.Label(p, text="  напр: mp3  или  jpg", bg=SURFACE,
                 fg=TEXT3, font=("Consolas", 8)).pack(anchor="w", padx=10)

        tk.Frame(p, bg=BORDER, height=1).pack(fill="x", padx=8, pady=12)

        _btn(p, "  Очистить  ", self._clear_results,
             bg="#150000", fg=TEXT2, abg="#2a0000").pack(fill="x", padx=10, pady=2)

    # ══════════════════════════════════════════════════════════════════════════

    def _ttk_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TProgressbar",
                    troughcolor=SURFACE, background=ACCENT,
                    bordercolor=BG, lightcolor=ACCENT, darkcolor=ACCENT_DIM,
                    thickness=3)

    # ══════════════════════════════════════════════════════════════════════════
    # EVENTS
    # ══════════════════════════════════════════════════════════════════════════

    def _on_ext_only_toggle(self):
        """When ext-only mode is on, disable name-based filters and grey search entry."""
        is_on = self._ext_only_on.get()
        # disable regular ext checkboxes and custom ext
        state = "disabled" if is_on else "normal"
        for w in self._ext_widgets:
            w.config(state=state)
        self._cust_entry.config(state=state)
        # grey out the main search entry (query ignored in ext-only mode)
        self._entry.config(state="disabled" if is_on else "normal")
        self._exact_cb.config(state="disabled" if is_on else "normal")

    def _on_folder_mode_toggle(self):
        """Disable extension filters when folder mode is on (folders have no extension)."""
        is_folder = self._folder_mode.get()
        state = "disabled" if is_folder else "normal"
        for w in self._ext_widgets:
            w.config(state=state)
        self._cust_entry.config(state=state)

    def _on_scope_change(self):
        st = "normal" if self._scope.get() == "custom" else "disabled"
        self._dir_btn.config(state=st)

    def _choose_dir(self):
        d = filedialog.askdirectory(title="Выберите папку")
        if d:
            self._custom_dir.set(d.replace("/", "\\"))

    def _on_ext_toggle(self, key):
        if key == "all" and self._ext_all.get():
            self._ext_pdf.set(False)
            self._ext_docx.set(False)
            self._ext_py.set(False)
        elif key != "all":
            if self._ext_pdf.get() or self._ext_docx.get() or self._ext_py.get():
                self._ext_all.set(False)

    def _clear_results(self):
        self._listbox.delete(0, "end")
        self._paths.clear()
        self._result_count = 0
        self._count_var.set("")
        self._status_var.set("результаты очищены")

    # ══════════════════════════════════════════════════════════════════════════
    # SEARCH
    # ══════════════════════════════════════════════════════════════════════════

    def _get_extensions(self):
        if self._custom_ext_on.get():
            raw = self._custom_ext_val.get().strip().lower()
            if raw:
                return frozenset(e.strip().lstrip(".") for e in raw.split(",") if e.strip())
        if self._ext_all.get():
            return None
        exts = set()
        if self._ext_pdf.get():  exts.add("pdf")
        if self._ext_docx.get(): exts.add("docx")
        if self._ext_py.get():   exts.add("py")
        return frozenset(exts) if exts else None

    def _get_roots(self):
        scope = self._scope.get()
        if scope == "users":
            return [r"C:\Users"]
        if scope == "full":
            return [f"{c}:\\" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                    if os.path.exists(f"{c}:\\")]
        return [self._custom_dir.get()]

    def _start_search(self):
        ext_only = self._ext_only_on.get()
        ext_only_val = self._ext_only_val.get().strip().lower().lstrip(".")

        if ext_only:
            if not ext_only_val:
                messagebox.showwarning("FileFinder", "Введите расширение для поиска.")
                return
            query_low = ""
            keywords  = []
        else:
            query = self._search_var.get().strip()
            if not query:
                messagebox.showwarning("FileFinder", "Введите запрос.")
                return
            query_low = query.lower()
            keywords  = [w for w in query_low.split() if w]

        if self._search_thread and self._search_thread.is_alive():
            return

        self._clear_results()
        self._stop_flag.clear()
        self._btn_go.config(state="disabled")
        self._btn_stop.config(state="normal")
        self._pbar.start(10)
        label = f"*.{ext_only_val}" if ext_only else repr(query_low)
        self._status_var.set(f"поиск: {label} …")

        extensions = frozenset([ext_only_val]) if ext_only else self._get_extensions()
        roots      = self._get_roots()
        exact      = self._exact_mode.get()
        folder     = self._folder_mode.get()

        self._search_thread = threading.Thread(
            target=self._worker,
            args=(query_low, keywords, extensions, roots, exact, folder, ext_only),
            daemon=True
        )
        self._search_thread.start()

    def _stop_search(self):
        self._stop_flag.set()

    def _worker(self, query_low, keywords, extensions, roots, exact, folder, ext_only=False):
        try:
            for root_dir in roots:
                if self._stop_flag.is_set():
                    break
                for dirpath, dirs, files in os.walk(root_dir):
                    if self._stop_flag.is_set():
                        break
                    short = dirpath if len(dirpath) <= 70 else "…" + dirpath[-67:]
                    self.after(0, self._status_var.set, short)
                    try:
                        if folder:
                            for dname in dirs:
                                if self._stop_flag.is_set():
                                    break
                                dname_lower = dname.lower()
                                if exact:
                                    if dname_lower != query_low:
                                        continue
                                else:
                                    if not all(kw in dname_lower for kw in keywords):
                                        continue
                                full = os.path.join(dirpath, dname)
                                self.after(0, self._add_result, dname, full, True)
                        else:
                            for fname in files:
                                if self._stop_flag.is_set():
                                    break
                                fname_lower = fname.lower()

                                if "." in fname_lower:
                                    stem, ext = fname_lower.rsplit(".", 1)
                                else:
                                    stem, ext = fname_lower, ""

                                # extension filter
                                if extensions and ext not in extensions:
                                    continue

                                # ext-only mode: no name check needed
                                if not ext_only:
                                    if exact:
                                        if stem != query_low:
                                            continue
                                    else:
                                        if not all(kw in fname_lower for kw in keywords):
                                            continue

                                full = os.path.join(dirpath, fname)
                                self.after(0, self._add_result, fname, full, False)
                    except (PermissionError, OSError):
                        pass
        finally:
            self.after(0, self._search_done)

    def _add_result(self, name, full_path, is_folder=False):
        self._result_count += 1
        n    = self._result_count
        icon = "📁" if is_folder else "  "
        line = f"  {n:>5}  {icon}  {name:<42}  {full_path}"
        self._listbox.insert("end", line)
        self._paths.append((full_path, is_folder))

        row = self._listbox.size() - 1
        if is_folder:
            self._listbox.itemconfig(row, fg="#b7c5c4",
                                     bg=SURFACE2 if row % 2 else SURFACE3)
        else:
            self._listbox.itemconfig(row, fg=TEXT,
                                     bg=SURFACE2 if row % 2 else SURFACE3)
        self._listbox.see("end")
        self._count_var.set(f"{n} найдено")

    def _search_done(self):
        self._pbar.stop()
        self._btn_go.config(state="normal")
        self._btn_stop.config(state="disabled")
        kind = "папок" if self._folder_mode.get() else "файлов"
        if self._stop_flag.is_set():
            self._status_var.set(f"остановлено  ·  найдено: {self._result_count}")
        else:
            self._status_var.set(f"готово  ·  найдено {kind}: {self._result_count}")

    # ══════════════════════════════════════════════════════════════════════════
    # OPEN IN EXPLORER
    # ══════════════════════════════════════════════════════════════════════════

    def _open_selected(self, _event=None):
        sel = self._listbox.curselection()
        if not sel:
            return
        row = sel[0]
        if row >= len(self._paths):
            return
        full_path, is_folder = self._paths[row]
        if not os.path.exists(full_path):
            messagebox.showerror("FileFinder",
                                 f"Не найдено (возможно удалено):\n{full_path}")
            return
        if is_folder:
            # open the folder itself
            subprocess.Popen(["explorer", full_path])
        else:
            # open parent folder with file selected
            subprocess.Popen(["explorer", "/select,", full_path])


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = FileSearchApp()
    app.mainloop()