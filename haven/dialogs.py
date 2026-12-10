"""Character and wallpaper pickers."""

import queue
import threading
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from . import characters, config, lookup, themes, wallpapers
from .chatview import FONT, SYMBOL_FONT, rounded

T = themes.current  # live theme colors
ERROR = "#B3412F"


def draw_avatar(cv, size, color, symbol):
    cv.delete("all")
    cv.create_oval(1, 1, size - 1, size - 1, fill=color, outline="")
    cv.create_text(size / 2, size / 2, text=symbol, fill="white",
                   font=(SYMBOL_FONT, max(9, int(size * 0.38))))


def make_avatar(parent, size, color, symbol, bg):
    cv = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0)
    draw_avatar(cv, size, color, symbol)
    return cv


def _bind_click(widget, handler):
    widget.bind("<Button-1>", handler)
    for child in widget.winfo_children():
        _bind_click(child, handler)


class _Modal(tk.Toplevel):
    def __init__(self, master, title):
        super().__init__(master)
        self.title(title)
        self.configure(bg=T["bg"])
        self.transient(master)
        self.resizable(False, False)
        self.body = tk.Frame(self, bg=T["bg"], padx=22, pady=18)
        self.body.pack(fill="both", expand=True)

    def _modal(self):
        self.update_idletasks()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.focus_set()


class CharacterDialog(_Modal):
    def __init__(self, master, current: characters.Character, on_save, helper=None):
        """helper (optional) has describe_local(name) -> str and
        search_online(name) -> (str, source_title). Both may be slow; they run in a thread."""
        super().__init__(master, "Choose your companion")
        self.on_save = on_save
        self.helper = helper
        self._results: queue.Queue = queue.Queue()
        self._working = False
        self.boxes: dict[str, tk.Frame] = {}
        is_custom = current.id == "custom"
        self.color = current.color if is_custom else characters.COLORS[1]
        self.symbol = current.symbol if is_custom else characters.SYMBOLS[1]
        b = self.body

        tk.Label(b, text="Choose your companion", font=(FONT, 15, "bold"), bg=T["bg"], fg=T["ink"]
                 ).grid(row=0, column=0, sticky="w")
        tk.Label(b, text="Pick a character, or describe your own. The character changes how "
                         "Haven talks. Privacy, safety rules and crisis help always stay the same.",
                 bg=T["bg"], fg=T["muted"], font=(FONT, 9), wraplength=600, justify="left"
                 ).grid(row=1, column=0, sticky="w", pady=(2, 10))

        grid = tk.Frame(b, bg=T["bg"])
        grid.grid(row=2, column=0, sticky="ew")
        for i, c in enumerate(characters.PRESETS):
            card = tk.Frame(grid, bg=T["panel"], padx=12, pady=10, cursor="hand2",
                            highlightthickness=2, highlightbackground=T["line"])
            card.grid(row=i // 3, column=i % 3, padx=5, pady=5, sticky="nsew")
            make_avatar(card, 36, c.color, c.symbol, T["panel"]).grid(row=0, column=0, rowspan=2,
                                                                 padx=(0, 10))
            tk.Label(card, text=c.name, bg=T["panel"], fg=T["ink"], font=(FONT, 10, "bold")
                     ).grid(row=0, column=1, sticky="w")
            tk.Label(card, text=c.tagline, bg=T["panel"], fg=T["muted"], font=(FONT, 9), wraplength=130,
                     justify="left").grid(row=1, column=1, sticky="w")
            _bind_click(card, lambda _e, cid=c.id: self._select(cid))
            self.boxes[c.id] = card
        for col in range(3):
            grid.columnconfigure(col, weight=1, uniform="cards")

        # ---- describe your own
        box = tk.Frame(b, bg=T["panel"], padx=14, pady=12, highlightthickness=2,
                       highlightbackground=T["line"])
        box.grid(row=3, column=0, sticky="ew", padx=5, pady=(10, 0))
        self.boxes["custom"] = box
        tk.Label(box, text="Or describe your own character", bg=T["panel"], fg=T["ink"],
                 font=(FONT, 11, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        tk.Label(box, text='Use simple words, for example: "Like Spider-Man: funny and brave, '
                           'cracks jokes but really cares" or "a calm anime mentor who believes '
                           'in me".', bg=T["panel"], fg=T["muted"], font=(FONT, 9), wraplength=560,
                 justify="left").grid(row=1, column=0, columnspan=2, sticky="w", pady=(2, 8))

        self.preview = make_avatar(box, 56, self.color, self.symbol, T["panel"])
        self.preview.grid(row=2, column=0, rowspan=4, sticky="n", padx=(0, 14))

        form = tk.Frame(box, bg=T["panel"])
        form.grid(row=2, column=1, sticky="w")
        tk.Label(form, text="Name", bg=T["panel"], fg=T["ink"], font=(FONT, 9)).grid(row=0, column=0, sticky="w")
        name_row = tk.Frame(form, bg=T["panel"])
        name_row.grid(row=1, column=0, sticky="w")
        self.name_e = ttk.Entry(name_row, width=28)
        self.name_e.pack(side="left")
        self.fill_btns = []
        if helper:
            b1 = ttk.Button(name_row, text="\u2728 Fill in with AI", style="Ghost.TButton",
                            command=self._fill_local)
            b1.pack(side="left", padx=(8, 0))
            self.fill_btns.append(b1)
            if config.ALLOW_ONLINE_LOOKUP:
                b2 = ttk.Button(name_row, text="Search online\u2026", style="Ghost.TButton",
                                command=self._fill_online)
                b2.pack(side="left", padx=(6, 0))
                self.fill_btns.append(b2)
        tk.Label(form, text="What are they like?", bg=T["panel"], fg=T["ink"], font=(FONT, 9)
                 ).grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.desc = tk.Text(form, height=3, width=56, wrap="word", font=(FONT, 10), relief="solid",
                            bd=1, padx=6, pady=4, bg=T["panel"], fg=T["ink"],
                            insertbackground=T["ink"])
        self.desc.grid(row=3, column=0, sticky="w")
        self.fill_info = tk.Label(form, text="", bg=T["panel"], fg=T["muted"], font=(FONT, 9),
                                  wraplength=460, justify="left")
        self.fill_info.grid(row=4, column=0, sticky="w")
        if is_custom:
            self.name_e.insert(0, current.name)
            self.desc.insert("1.0", current.style)

        row = tk.Frame(form, bg=T["panel"])
        row.grid(row=5, column=0, sticky="w", pady=(10, 0))
        tk.Label(row, text="Color", bg=T["panel"], fg=T["ink"], font=(FONT, 9), width=7, anchor="w"
                 ).pack(side="left")
        self.swatches = []
        for col in characters.COLORS:
            cv = tk.Canvas(row, width=26, height=26, bg=T["panel"], highlightthickness=0, cursor="hand2")
            cv.pack(side="left", padx=2)
            cv.bind("<Button-1>", lambda _e, c=col: self._set_color(c))
            self.swatches.append((cv, col))

        row = tk.Frame(form, bg=T["panel"])
        row.grid(row=6, column=0, sticky="w", pady=(6, 0))
        tk.Label(row, text="Symbol", bg=T["panel"], fg=T["ink"], font=(FONT, 9), width=7, anchor="w"
                 ).pack(side="left")
        self.symbol_labels = []
        for sym in characters.SYMBOLS:
            lbl = tk.Label(row, text=sym, font=(SYMBOL_FONT, 13), bg=T["panel"], fg=T["ink"], width=2,
                           cursor="hand2")
            lbl.pack(side="left", padx=1)
            lbl.bind("<Button-1>", lambda _e, s=sym: self._set_symbol(s))
            self.symbol_labels.append((lbl, sym))

        for w in (box, self.preview):
            w.bind("<Button-1>", lambda _e: self._select("custom"))
        for w in (self.name_e, self.desc):
            w.bind("<FocusIn>", lambda _e: self._select("custom"), add="+")

        # ---- footer
        self.err = tk.Label(b, text="", bg=T["bg"], fg=ERROR, font=(FONT, 9))
        self.err.grid(row=4, column=0, sticky="w", pady=(8, 0))
        foot = tk.Frame(b, bg=T["bg"])
        foot.grid(row=5, column=0, sticky="e", pady=(6, 0))
        ttk.Button(foot, text="Cancel", style="Ghost.TButton", command=self.destroy
                   ).pack(side="left", padx=(0, 8))
        ttk.Button(foot, text="Use this character", style="Accent.TButton", command=self._save
                   ).pack(side="left")

        self.choice = current.id
        self._refresh_custom()
        self._select(current.id)
        self._modal()

    # ---------------------------------------------- fill in from a name

    def _fill_local(self):
        self._start_fill(lambda name: (self.helper.describe_local(name), ""),
                         "Asking the AI on this computer about")

    def _fill_online(self):
        name = lookup.clean_name(self.name_e.get())
        if not name:
            self._show_info("Type the character's name first.", error=True)
            return
        if not messagebox.askyesno(
                "Search online",
                f'This looks up "{name}" on Wikipedia.\n\nOnly the character name is sent. '
                "Your chats and journal never leave this computer.\n\nSearch now?",
                parent=self):
            return
        self._start_fill(self.helper.search_online, "Searching Wikipedia for")

    def _start_fill(self, job, doing):
        if self._working:
            return
        name = lookup.clean_name(self.name_e.get())
        if not name:
            self._show_info("Type the character's name first.", error=True)
            return
        self._select("custom")
        self._working = True
        for btn in self.fill_btns:
            btn.state(["disabled"])
        self._show_info(f'{doing} "{name}"\u2026 this can take up to a minute.')

        def run():
            try:
                self._results.put(("ok", name, *job(name)))
            except Exception as e:   # shown to the user, never crashes the dialog
                self._results.put(("error", name, str(e), ""))

        threading.Thread(target=run, daemon=True).start()
        self.after(150, self._poll)

    def _poll(self):
        try:
            status, name, text, source = self._results.get_nowait()
        except queue.Empty:
            self.after(150, self._poll)
            return
        self._working = False
        for btn in self.fill_btns:
            btn.state(["!disabled"])
        if status == "error":
            self._show_info(text, error=True)
        elif not text:
            self._show_info(f'Couldn\'t find "{name}". Try Search online, or describe them '
                            "yourself in a few words.", error=True)
        else:
            self.desc.delete("1.0", "end")
            self.desc.insert("1.0", text)
            src = f" (from Wikipedia: {source})" if source else ""
            self._show_info(f"Is this right?{src} Edit anything that's wrong, then click "
                            "\u201cUse this character\u201d.")

    def _show_info(self, text, error=False):
        self.fill_info.configure(text=text, fg=ERROR if error else T["muted"])

    def _select(self, cid):
        self.choice = cid
        for key, frame in self.boxes.items():
            if key == cid:
                color = self.color if key == "custom" else next(
                    p.color for p in characters.PRESETS if p.id == key)
                frame.configure(highlightbackground=color)
            else:
                frame.configure(highlightbackground=T["line"])
        self.err.configure(text="")

    def _set_color(self, color):
        self.color = color
        self._refresh_custom()
        self._select("custom")

    def _set_symbol(self, symbol):
        self.symbol = symbol
        self._refresh_custom()
        self._select("custom")

    def _refresh_custom(self):
        draw_avatar(self.preview, 56, self.color, self.symbol)
        for cv, col in self.swatches:
            cv.delete("all")
            if col == self.color:
                cv.create_oval(1, 1, 25, 25, outline=col, width=2)
            cv.create_oval(5, 5, 21, 21, fill=col, outline="")
        for lbl, sym in self.symbol_labels:
            lbl.configure(bg=wallpapers.mix(self.color, T["panel"], 0.75) if sym == self.symbol
                          else T["panel"])

    def _save(self):
        if self.choice == "custom":
            name = self.name_e.get().strip()
            desc = self.desc.get("1.0", "end").strip()
            if not name or not desc:
                self.err.configure(text="Give your character a name and a few words about "
                                        "what they're like.")
                return
            c = characters.make_custom(name, desc, self.color, self.symbol)
        else:
            c = next(p for p in characters.PRESETS if p.id == self.choice)
        self.destroy()
        self.on_save(c)


class WallpaperDialog(_Modal):
    TW, TH = 170, 106

    def __init__(self, master, current_id, current_path, accent, on_pick):
        """on_pick(wall_id, path) -> bool (False if a picture couldn't be opened)."""
        super().__init__(master, "Chat wallpaper")
        self.on_pick, self.accent, self.path = on_pick, accent, current_path
        self.tiles: dict[str, tk.Frame] = {}
        self._thumbs = []
        b = self.body

        tk.Label(b, text="Choose a wallpaper", font=(FONT, 15, "bold"), bg=T["bg"], fg=T["ink"]
                 ).grid(row=0, column=0, sticky="w")
        tk.Label(b, text="Click one to try it. Your own picture stays on this computer.",
                 bg=T["bg"], fg=T["muted"], font=(FONT, 9)).grid(row=1, column=0, sticky="w", pady=(2, 10))

        grid = tk.Frame(b, bg=T["bg"])
        grid.grid(row=2, column=0)
        options = [(wid, label) for wid, (label, _fn) in wallpapers.WALLPAPERS.items()]
        if current_path:
            options.append(("custom", "My picture"))
        for i, (wid, label) in enumerate(options):
            self._tile(grid, wid, label).grid(row=i // 4, column=i % 4, padx=5, pady=5)

        foot = tk.Frame(b, bg=T["bg"])
        foot.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(foot, text="Use my own picture…", style="Ghost.TButton",
                   command=self._browse).pack(side="left")
        if not wallpapers.HAS_PIL:
            tk.Label(foot, text="PNG or GIF (install Pillow for JPG)", bg=T["bg"], fg=T["muted"],
                     font=(FONT, 8)).pack(side="left", padx=8)
        ttk.Button(foot, text="Done", style="Accent.TButton", command=self.destroy
                   ).pack(side="right")

        self._highlight(current_id)
        self._modal()

    def _tile(self, parent, wid, label):
        frame = tk.Frame(parent, bg=T["panel"], padx=4, pady=4, highlightthickness=2,
                         highlightbackground=T["line"], cursor="hand2")
        cv = tk.Canvas(frame, width=self.TW, height=self.TH, highlightthickness=0, bd=0)
        cv.pack()
        img = None
        if wid == "custom":
            img = wallpapers.load_image(self.path, self.TW, self.TH)
            self._thumbs.append(img)
        wallpapers.draw(cv, self.TW, self.TH, wid, "w", img)
        cv.create_polygon(*rounded(10, 14, 112, 38, 10), smooth=True, fill=T["panel"], outline=T["line"])
        cv.create_polygon(*rounded(64, 48, self.TW - 10, 72, 10), smooth=True, fill=self.accent,
                          outline="")
        tk.Label(frame, text=label, bg=T["panel"], fg=T["ink"], font=(FONT, 9)).pack(pady=(4, 0))
        _bind_click(frame, lambda _e: self._pick(wid, self.path if wid == "custom" else None))
        self.tiles[wid] = frame
        return frame

    def _highlight(self, wid):
        for key, frame in self.tiles.items():
            frame.configure(highlightbackground=self.accent if key == wid else T["line"])

    def _pick(self, wid, path=None):
        if self.on_pick(wid, path):
            self._highlight(wid)

    def _browse(self):
        path = filedialog.askopenfilename(parent=self, title="Choose a picture",
                                          filetypes=wallpapers.FILETYPES)
        if path and self.on_pick("custom", path):
            self.destroy()


class ThemeDialog(_Modal):
    TW, TH = 150, 96

    def __init__(self, master, current_id, current_color, accent, on_pick):
        """on_pick(theme_id, color) applies a theme. The dialog repaints itself after a pick."""
        super().__init__(master, "App colors")
        self.on_pick, self.accent = on_pick, accent
        self.current_id, self.color = current_id, current_color
        self._build()
        self._modal()

    def _build(self):
        for w in self.body.winfo_children():
            w.destroy()
        self.configure(bg=T["bg"])
        b = self.body
        b.configure(bg=T["bg"])
        self.tiles = {}
        tk.Label(b, text="App colors", font=(FONT, 15, "bold"), bg=T["bg"], fg=T["ink"]
                 ).grid(row=0, column=0, sticky="w")
        tk.Label(b, text="Change the background, panels and text colors. Click one to try it.",
                 bg=T["bg"], fg=T["muted"], font=(FONT, 9)).grid(row=1, column=0, sticky="w",
                                                                  pady=(2, 10))
        grid = tk.Frame(b, bg=T["bg"])
        grid.grid(row=2, column=0)
        options = [(tid, label, None) for tid, (label, _c) in themes.THEMES.items()]
        if self.color:
            options.append(("custom", "My color", self.color))
        for i, (tid, label, color) in enumerate(options):
            self._tile(grid, tid, label, color).grid(row=i // 4, column=i % 4, padx=5, pady=5)

        foot = tk.Frame(b, bg=T["bg"])
        foot.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        ttk.Button(foot, text="Pick my own color\u2026", style="Ghost.TButton",
                   command=self._choose).pack(side="left")
        ttk.Button(foot, text="Done", style="Accent.TButton", command=self.destroy
                   ).pack(side="right")

    def _tile(self, parent, tid, label, color):
        t = themes.build(tid, color)
        selected = tid == self.current_id
        frame = tk.Frame(parent, bg=T["panel"], padx=4, pady=4, highlightthickness=2,
                         highlightbackground=self.accent if selected else T["line"],
                         cursor="hand2")
        cv = tk.Canvas(frame, width=self.TW, height=self.TH, highlightthickness=0, bd=0,
                       bg=t["bg"])
        cv.pack()
        W, H = self.TW, self.TH
        cv.create_rectangle(0, 0, W, 22, fill=t["panel"], outline="")
        cv.create_line(0, 22, W, 22, fill=t["line"])
        cv.create_oval(6, 5, 18, 17, fill=self.accent, outline="")
        cv.create_rectangle(24, 9, 70, 13, fill=t["ink"], outline="")
        cv.create_polygon(*rounded(8, 30, 104, 56, 9), smooth=True, fill=t["panel"],
                          outline=t["line"])
        cv.create_rectangle(16, 39, 88, 42, fill=t["ink"], outline="")
        cv.create_rectangle(16, 46, 66, 49, fill=t["muted"], outline="")
        cv.create_polygon(*rounded(60, 62, W - 8, 84, 9), smooth=True, fill=self.accent,
                          outline="")
        tk.Label(frame, text=label, bg=T["panel"], fg=T["ink"], font=(FONT, 9)).pack(pady=(4, 0))
        _bind_click(frame, lambda _e: self._pick(tid, color))
        self.tiles[tid] = frame
        return frame

    def _pick(self, tid, color=None):
        self.on_pick(tid, color)
        self.current_id = tid
        if tid == "custom":
            self.color = color
        self.after(10, self._build)  # rebuild inside the new colors

    def _choose(self):
        _rgb, hexcolor = colorchooser.askcolor(color=self.color or T["panel"], parent=self,
                                               title="Pick your app color")
        if hexcolor:
            self._pick("custom", hexcolor.upper())
