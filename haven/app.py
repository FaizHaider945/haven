"""Desktop UI (Tkinter, ships with Python on Windows)."""

import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from . import characters, config, lookup, prompts, themes, wallpapers
from .chatview import FONT, ChatView
from .dialogs import CharacterDialog, ThemeDialog, WallpaperDialog, draw_avatar, make_avatar
from .engine import Companion
from .knowledge import KnowledgeBase
from .llm import OllamaClient, OllamaError
from .safety import helplines_text, load_helplines
from .storage import Vault

C = themes.current  # live theme colors (changed in place by themes.apply)


class HavenApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Haven — private support companion")
        self.geometry("980x720")
        self.minsize(700, 560)
        self.configure(bg=C["bg"])
        self._painted: list = []   # (widget, {option: theme key}) repainted on theme change
        self.character = characters.DEFAULT
        self.style = ttk.Style(self)
        self._style()

        self.vault = Vault(config.data_dir() / "haven.db")
        self.helplines = load_helplines()
        self.events: queue.Queue = queue.Queue()
        self.companion: Companion | None = None
        self.settings: dict = {}
        self.busy = False
        self._mood_entries: list[dict] = []

        self.protocol("WM_DELETE_WINDOW", self._quit)
        self._show_unlock()

    # ------------------------------------------------------------- styling

    def _style(self):
        s = self.style
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", font=(FONT, 10))
        s.configure("TFrame", background=C["bg"])
        s.configure("TLabel", background=C["bg"], foreground=C["ink"])
        s.configure("Muted.TLabel", foreground=C["muted"])
        for name, bg in (("Card", C["panel"]), ("Header", C["panel"])):
            s.configure(f"{name}.TFrame", background=bg)
            s.configure(f"{name}.TLabel", background=bg, foreground=C["ink"])
            s.configure(f"{name}Muted.TLabel", background=bg, foreground=C["muted"],
                        font=(FONT, 9))
        s.configure("CardTitle.TLabel", background=C["panel"], foreground=C["ink"],
                    font=(FONT, 20, "bold"))
        s.configure("CardError.TLabel", background=C["panel"], foreground=C["help"])
        s.configure("HeaderName.TLabel", background=C["panel"], foreground=C["ink"],
                    font=(FONT, 13, "bold"))
        s.configure("Ghost.TButton", background=C["panel"], foreground=C["ink"],
                    bordercolor=C["line"], lightcolor=C["panel"], darkcolor=C["panel"],
                    padding=(12, 5))
        s.map("Ghost.TButton", background=[("active", C["hover"])])
        s.configure("Help.TButton", background=C["help"], foreground="white", borderwidth=0,
                    padding=(12, 5))
        s.map("Help.TButton", background=[("active", "#8E3122")])
        s.configure("TNotebook", background=C["bg"], borderwidth=0, bordercolor=C["line"])
        s.configure("TNotebook.Tab", padding=(16, 6), background=C["bg"], foreground=C["muted"],
                    bordercolor=C["line"], lightcolor=C["bg"])
        s.configure("TEntry", fieldbackground=C["panel"], foreground=C["ink"],
                    insertcolor=C["ink"], bordercolor=C["line"])
        s.configure("Vertical.TScrollbar", background=C["panel"], troughcolor=C["bg"],
                    bordercolor=C["line"], arrowcolor=C["muted"], lightcolor=C["panel"],
                    darkcolor=C["panel"])
        s.configure("Treeview", background=C["panel"], fieldbackground=C["panel"],
                    foreground=C["ink"], bordercolor=C["line"])
        s.configure("Treeview.Heading", background=C["bg"], foreground=C["ink"],
                    bordercolor=C["line"])
        s.map("Treeview.Heading", background=[("active", C["hover"])])
        self._set_accent(self.character.color)

    def _set_accent(self, color):
        """The send button, tabs and highlights follow the character's color."""
        dark = wallpapers.mix(color, "#000000", 0.2)
        self.style.configure("Accent.TButton", background=color, foreground="white",
                             borderwidth=0, padding=(18, 8))
        self.style.map("Accent.TButton",
                       background=[("disabled", wallpapers.mix(color, "#FFFFFF", 0.55)),
                                   ("active", dark)])
        self.style.map("TNotebook.Tab", foreground=[("selected", color)],
                       background=[("selected", C["panel"])])

    def _paint(self, widget, **opts):
        """Color a plain Tk widget from the theme now, and again whenever the theme changes.
        opts maps a Tk option to a theme key, e.g. bg="panel"."""
        self._painted.append((widget, opts))
        widget.configure(**{opt: C[key] for opt, key in opts.items()})
        return widget

    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    # -------------------------------------------------------------- unlock

    def _show_unlock(self):
        self._clear()
        new = not self.vault.exists()
        cv = tk.Canvas(self, highlightthickness=0, bd=0, bg=C["bg"])
        cv.pack(fill="both", expand=True)
        card = ttk.Frame(cv, style="Card.TFrame", padding=36)
        win = cv.create_window(0, 0, window=card, anchor="center")

        def redraw(e):
            cv.delete("wall")
            wallpapers.draw(cv, e.width, e.height, "sage", "wall")
            cv.tag_lower("wall")
            cv.coords(win, e.width / 2, e.height * 0.46)

        cv.bind("<Configure>", redraw)

        make_avatar(card, 52, C["accent"], "✿", C["panel"]).pack(anchor="w", pady=(0, 10))
        ttk.Label(card, text="Haven", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(card, text="Private support that never leaves this computer.",
                  style="CardMuted.TLabel").pack(anchor="w", pady=(0, 16))
        info = (
            "Create a passphrase. It encrypts your conversations and journal.\n"
            "If you forget it, your data cannot be recovered by anyone."
            if new else "Enter your passphrase to unlock."
        )
        ttk.Label(card, text=info, style="Card.TLabel", wraplength=380, justify="left"
                  ).pack(anchor="w", pady=(0, 10))

        p1 = ttk.Entry(card, show="•", width=40)
        p1.pack(fill="x", pady=4)
        p2 = None
        if new:
            ttk.Label(card, text="Confirm passphrase", style="CardMuted.TLabel"
                      ).pack(anchor="w", pady=(8, 0))
            p2 = ttk.Entry(card, show="•", width=40)
            p2.pack(fill="x", pady=4)
        err = ttk.Label(card, text="", style="CardError.TLabel")
        err.pack(anchor="w", pady=(6, 0))

        def submit(_event=None):
            pw = p1.get()
            if new:
                if len(pw) < 8:
                    err.config(text="Please use at least 8 characters.")
                    return
                if pw != p2.get():
                    err.config(text="The passphrases don't match.")
                    return
                self.vault.create(pw)
            elif not self.vault.unlock(pw):
                err.config(text="That passphrase didn't work.")
                p1.delete(0, "end")
                return
            self._start_main()

        ttk.Button(card, text="Create" if new else "Unlock", style="Accent.TButton",
                   command=submit).pack(anchor="w", pady=(12, 0))
        p1.bind("<Return>", submit)
        if p2:
            p2.bind("<Return>", submit)
        p1.focus_set()

    # ---------------------------------------------------------------- main

    def _start_main(self):
        self._clear()
        try:
            client = OllamaClient()
        except ValueError as e:
            messagebox.showerror("Haven", str(e))
            self._quit()
            return
        self.settings = self.vault.get_settings()
        self.character = characters.from_dict(self.settings.get("character"))
        themes.apply(self.settings.get("theme", "light"), self.settings.get("theme_color"))
        self._painted = []
        self._style()
        self.configure(bg=C["bg"])
        self.kb = KnowledgeBase(config.KNOWLEDGE_DIR)
        # The classic window doesn't ask for age. Until an age group has been set in the
        # modern window, it uses the safer teen rules.
        self.teen = self.settings.get("age") != "adult"
        if self.teen and self.character.id == "custom":
            self.character = characters.DEFAULT
        self.companion = Companion(client, self.vault, self.kb,
                                   self.helplines, character=self.character, teen=self.teen,
                                   safety_plan=self.settings.get("safety_plan"))
        self._build_menu()
        self._build_header()

        self.status = ttk.Label(self, text="Checking the local model…", style="Muted.TLabel",
                                padding=(14, 4))
        self.status.pack(side="bottom", fill="x")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=(8, 0))
        self.nb = nb
        talk, mood = ttk.Frame(nb, padding=(0, 8, 0, 6)), ttk.Frame(nb, padding=12)
        library = ttk.Frame(nb, padding=12)
        nb.add(talk, text="Talk")
        nb.add(mood, text="Mood journal")
        nb.add(library, text="Library")
        self._build_talk(talk)
        self._build_mood(mood)
        self._build_library(library)

        self.chat.set_wallpaper(self.settings.get("wallpaper", "sage"),
                                self.settings.get("wallpaper_path"))
        self._apply_character(self.character)
        self._greet()
        threading.Thread(target=self._health_check, args=(client,), daemon=True).start()
        self.after(40, self._drain_events)

    def _build_menu(self):
        bar = tk.Menu(self)
        m = tk.Menu(bar, tearoff=0)
        m.add_command(label="Crisis help lines", command=self._show_help)
        m.add_command(label="Start a new conversation", command=self._new_conversation)
        m.add_command(label="Change character…", command=self._open_characters)
        m.add_command(label="Change wallpaper…", command=self._open_wallpapers)
        m.add_command(label="Change app colors…", command=self._open_themes)
        m.add_separator()
        m.add_command(label="Delete all my data…", command=self._delete_all)
        m.add_command(label="Quit", command=self._quit)
        bar.add_cascade(label="Haven", menu=m)
        self.config(menu=bar)

    def _build_header(self):
        hdr = ttk.Frame(self, style="Header.TFrame", padding=(16, 10))
        hdr.pack(fill="x")
        self.head_avatar = make_avatar(hdr, 42, self.character.color, self.character.symbol,
                                       C["panel"])
        self._paint(self.head_avatar, bg="panel")
        self.head_avatar.pack(side="left")
        txt = ttk.Frame(hdr, style="Header.TFrame")
        txt.pack(side="left", padx=12)
        self.head_name = ttk.Label(txt, text=self.character.name, style="HeaderName.TLabel")
        self.head_name.pack(anchor="w")
        ttk.Label(txt, text="Private · offline · encrypted on this computer",
                  style="HeaderMuted.TLabel").pack(anchor="w")
        ttk.Button(hdr, text="Get help now", style="Help.TButton", command=self._show_help
                   ).pack(side="right")
        ttk.Button(hdr, text="Wallpaper", style="Ghost.TButton", command=self._open_wallpapers
                   ).pack(side="right", padx=8)
        ttk.Button(hdr, text="Colors", style="Ghost.TButton", command=self._open_themes
                   ).pack(side="right")
        ttk.Button(hdr, text="Character", style="Ghost.TButton", command=self._open_characters
                   ).pack(side="right")
        self._paint(tk.Frame(self, height=1), bg="line").pack(fill="x")

    # ---------------------------------------------------------------- talk

    def _build_talk(self, parent):
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)
        self.chat = ChatView(parent)
        self.chat.grid(row=0, column=0, sticky="nsew")

        bar = self._paint(tk.Frame(parent, highlightthickness=1), bg="panel",
                          highlightbackground="line")
        bar.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        bar.columnconfigure(0, weight=1)
        self.entry = tk.Text(bar, height=2, wrap="word", font=(FONT, 11), relief="flat", bd=0,
                             padx=12, pady=10, highlightthickness=0)
        self._paint(self.entry, bg="panel", fg="ink", insertbackground="ink")
        self.entry.grid(row=0, column=0, sticky="ew")
        self.send_btn = ttk.Button(bar, text="Send", style="Accent.TButton", command=self._send)
        self.send_btn.grid(row=0, column=1, padx=8, pady=8)
        ttk.Label(parent, text="Enter to send · Shift+Enter for a new line",
                  style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(4, 0))
        self.entry.bind("<Return>", self._on_enter)
        self.entry.focus_set()

    def _greet(self):
        self.chat.add("note", prompts.PRIVACY_NOTE.format(name=self.character.name))
        self.chat.add("assistant", self.character.greeting)

    def _on_enter(self, event):
        if event.state & 0x0001:   # Shift held: newline
            return None
        self._send()
        return "break"

    def _send(self):
        if self.busy or not self.companion:
            return
        text = self.entry.get("1.0", "end").strip()
        if not text:
            return
        self.entry.delete("1.0", "end")
        self.chat.add("user", text)
        self.chat.start_typing()
        self.busy = True
        self.send_btn.state(["disabled"])
        threading.Thread(target=self._worker, args=(text,), daemon=True).start()

    def _worker(self, text):
        try:
            for event in self.companion.respond(text):
                self.events.put(event)
        except Exception as e:  # keep the UI alive whatever happens
            self.events.put(("error", f"Something went wrong: {e}"))
        finally:
            self.events.put(("finished", None))

    def _health_check(self, client):
        ok, msg = client.health()
        self.events.put(("status", ("✓ " if ok else "⚠ ") + msg))

    def _drain_events(self):
        tokens: list[str] = []

        def flush():
            if tokens:
                self.chat.stream("".join(tokens))
                tokens.clear()

        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "token":
                    tokens.append(payload)
                    continue
                flush()
                if kind == "crisis":
                    self.chat.insert_before_typing("crisis", payload)
                elif kind == "replace":
                    self.chat.replace_reply(payload)
                elif kind == "done":
                    self.chat.end_reply()
                elif kind == "error":
                    self.chat.end_reply()
                    self.chat.add("note", payload)
                elif kind == "status":
                    self.status.config(text=payload)
                elif kind == "finished":
                    self.chat.end_reply()
                    self.busy = False
                    self.send_btn.state(["!disabled"])
                    self.entry.focus_set()
        except queue.Empty:
            pass
        flush()
        self.after(40, self._drain_events)

    def _new_conversation(self):
        if self.busy or not self.companion:
            return
        self.companion.new_session()
        self.chat.clear()
        self._greet()

    # ---------------------------------------------- character and wallpaper

    def _apply_character(self, c):
        self.character = c
        if self.companion:
            self.companion.character = c
        self._set_accent(c.color)
        self.chat.set_character(c.name, c.color, c.symbol)
        draw_avatar(self.head_avatar, 42, c.color, c.symbol)
        self.head_name.config(text=c.name)

    def _open_characters(self):
        if self.busy or not self.companion:
            return
        CharacterDialog(self, self.character, self._character_chosen, helper=self._lookup)

    @property
    def _lookup(self):
        client = self.companion.client

        class Helper:
            @staticmethod
            def describe_local(name):
                try:
                    return lookup.describe_local(client, name)
                except OllamaError as e:
                    raise lookup.LookupError_(str(e)) from e

            @staticmethod
            def search_online(name):
                try:
                    return lookup.search_online(client, name)
                except OllamaError as e:
                    raise lookup.LookupError_(str(e)) from e

        return Helper

    def _character_chosen(self, c):
        if c == self.character:
            return
        if self.teen and c.id == "custom":
            messagebox.showinfo("Haven", "Custom characters are for adults (18+). If you're an "
                                         "adult, open Haven's modern window once to set your age group.")
            return
        self._apply_character(c)
        self.settings["character"] = characters.to_dict(c)
        self.vault.save_settings(self.settings)
        self.chat.add("note", f"You're now talking with {c.name}.")
        self.chat.add("assistant", c.greeting)

    def _open_wallpapers(self):
        if not self.companion:
            return
        WallpaperDialog(self, self.chat.wall_id, self.settings.get("wallpaper_path"),
                        self.character.color, self._wallpaper_chosen)

    def _wallpaper_chosen(self, wall_id, path=None) -> bool:
        if not self.chat.set_wallpaper(wall_id, path):
            messagebox.showerror("Haven", "Couldn't open that picture. Try a PNG file, or "
                                          "install Pillow (pip install pillow) for JPG.")
            return False
        self.settings["wallpaper"] = wall_id
        if wall_id == "custom":
            self.settings["wallpaper_path"] = path
        self.vault.save_settings(self.settings)
        return True

    def _open_themes(self):
        if not self.companion:
            return
        ThemeDialog(self, self.settings.get("theme", "light"), self.settings.get("theme_color"),
                    self.character.color, self._theme_chosen)

    def _theme_chosen(self, theme_id, color=None):
        themes.apply(theme_id, color)
        self._style()
        self.configure(bg=C["bg"])
        alive = []
        for widget, opts in self._painted:
            try:
                widget.configure(**{opt: C[key] for opt, key in opts.items()})
                alive.append((widget, opts))
            except tk.TclError:   # widget was closed
                pass
        self._painted = alive
        self.chat.set_theme()
        self._draw_mood_chart()
        self.settings["theme"] = theme_id
        if theme_id == "custom":
            self.settings["theme_color"] = color
        self.vault.save_settings(self.settings)

    # ---------------------------------------------------------------- mood

    def _build_mood(self, p):
        p.columnconfigure(0, weight=1)
        ttk.Label(p, text="How are you feeling right now?", font=(FONT, 12, "bold")).grid(
            row=0, column=0, sticky="w")
        ttk.Label(p, text="1 = very low   ·   10 = very good", style="Muted.TLabel").grid(
            row=1, column=0, sticky="w")

        self.mood_var = tk.IntVar(value=5)
        scale = tk.Scale(p, from_=1, to=10, orient="horizontal", variable=self.mood_var,
                         length=340, highlightthickness=0, font=(FONT, 10), bd=0)
        self._paint(scale, bg="bg", fg="ink", troughcolor="line", activebackground="hover")
        scale.grid(row=2, column=0, sticky="w")

        ttk.Label(p, text="Anything you want to note? (optional)", style="Muted.TLabel").grid(
            row=3, column=0, sticky="w", pady=(8, 2))
        self.mood_note = tk.Text(p, height=3, wrap="word", font=(FONT, 10), relief="solid", bd=1,
                                 padx=6, pady=4)
        self._paint(self.mood_note, bg="panel", fg="ink", insertbackground="ink")
        self.mood_note.grid(row=4, column=0, sticky="ew")
        ttk.Button(p, text="Save entry", style="Accent.TButton", command=self._save_mood).grid(
            row=5, column=0, sticky="w", pady=(8, 12))

        self.mood_canvas = self._paint(tk.Canvas(p, height=140, highlightthickness=0), bg="panel")
        self.mood_canvas.grid(row=6, column=0, sticky="ew")
        self.mood_canvas.bind("<Configure>", lambda _e: self._draw_mood_chart())

        self.mood_tree = ttk.Treeview(p, columns=("when", "mood", "note"), show="headings", height=7)
        for col, title, width in (("when", "When", 150), ("mood", "Mood", 60), ("note", "Note", 400)):
            self.mood_tree.heading(col, text=title)
            self.mood_tree.column(col, width=width, anchor="w", stretch=(col == "note"))
        self.mood_tree.grid(row=7, column=0, sticky="nsew", pady=(12, 0))
        p.rowconfigure(7, weight=1)
        self._refresh_moods()

    def _save_mood(self):
        note = self.mood_note.get("1.0", "end").strip()
        self.vault.add_mood(self.mood_var.get(), note)
        self.mood_note.delete("1.0", "end")
        self._refresh_moods()

    def _refresh_moods(self):
        self._mood_entries = self.vault.moods(limit=60)
        self.mood_tree.delete(*self.mood_tree.get_children())
        for e in self._mood_entries:
            when = datetime.fromtimestamp(e["ts"]).strftime("%a %d %b, %H:%M")
            self.mood_tree.insert("", "end", values=(when, e["score"], e["note"].replace("\n", " ")))
        self._draw_mood_chart()

    def _draw_mood_chart(self):
        cv = self.mood_canvas
        cv.delete("all")
        color = self.character.color
        w, h = max(cv.winfo_width(), 200), int(cv["height"])
        pad_l, pad_r, pad_t, pad_b = 34, 16, 14, 18
        points = list(reversed(self._mood_entries[:30]))  # oldest -> newest
        for v in (1, 5, 10):
            y = pad_t + (10 - v) / 9 * (h - pad_t - pad_b)
            cv.create_line(pad_l, y, w - pad_r, y, fill=C["line"])
            cv.create_text(pad_l - 10, y, text=str(v), fill=C["muted"], font=(FONT, 8))
        if not points:
            cv.create_text(w / 2, h / 2, text="Your last 30 entries will appear here",
                           fill=C["muted"], font=(FONT, 9))
            return
        step = (w - pad_l - pad_r) / max(len(points) - 1, 1)
        xy = []
        for i, e in enumerate(points):
            x = pad_l + i * step if len(points) > 1 else (w + pad_l - pad_r) / 2
            y = pad_t + (10 - e["score"]) / 9 * (h - pad_t - pad_b)
            xy.append((x, y))
        if len(xy) > 1:
            cv.create_line(*[c for p in xy for c in p], fill=color, width=2, smooth=True)
        for x, y in xy:
            cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline="")

    # ------------------------------------------------------------- library

    EVIDENCE_COLORS = (("strong", "#2E8B57"), ("well-established", "#2E8B57"),
                       ("moderate", "#3A7BD5"), ("promising", "#3A7BD5"))

    @classmethod
    def _evidence_level(cls, evidence):
        """('Strong', color) from an evidence line like 'Strong: 218 trials'."""
        label = evidence.split(":")[0].split(";")[0].strip() if evidence else "General"
        low = label.lower()
        color = next((c for key, c in cls.EVIDENCE_COLORS if low.startswith(key)), "#C77C02")
        return label, color

    def _build_library(self, p):
        p.columnconfigure(1, weight=1)
        p.rowconfigure(2, weight=1)
        ttk.Label(p, text="Research library", font=(FONT, 12, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(p, text="What helps, and how strong the research is. Everything here is "
                          "stored on this computer.", style="Muted.TLabel").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 8))

        left = ttk.Frame(p)
        left.grid(row=2, column=0, sticky="nsw", padx=(0, 12))
        left.rowconfigure(1, weight=1)
        self.lib_search = ttk.Entry(left, width=34)
        self.lib_search.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.lib_search.bind("<KeyRelease>", lambda _e: self._fill_library())
        self.lib_list = ttk.Treeview(left, columns=("topic", "level"), show="headings",
                                     selectmode="browse", height=18)
        self.lib_list.heading("topic", text="Topic")
        self.lib_list.heading("level", text="Evidence")
        self.lib_list.column("topic", width=230, anchor="w")
        self.lib_list.column("level", width=90, anchor="w")
        self.lib_list.grid(row=1, column=0, sticky="nsew")
        self.lib_list.bind("<<TreeviewSelect>>", lambda _e: self._show_note())

        right = ttk.Frame(p)
        right.grid(row=2, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)
        self.lib_text = tk.Text(right, wrap="word", relief="flat", bd=0, padx=18, pady=14,
                                font=(FONT, 11), state="disabled", cursor="arrow",
                                highlightthickness=1, spacing1=2, spacing3=3)
        self._paint(self.lib_text, bg="panel", fg="ink", highlightbackground="line")
        sb = ttk.Scrollbar(right, command=self.lib_text.yview)
        self.lib_text.configure(yscrollcommand=sb.set)
        self.lib_text.grid(row=0, column=0, sticky="nsew")
        sb.grid(row=0, column=1, sticky="ns")
        self.lib_text.tag_configure("title", font=(FONT, 16, "bold"), spacing3=6)
        self.lib_text.tag_configure("level", font=(FONT, 10, "bold"))
        self.lib_text.tag_configure("head", font=(FONT, 10, "bold"), spacing1=10)
        self.lib_text.tag_configure("small", font=(FONT, 9))

        foot = ttk.Frame(right)
        foot.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Label(foot, text="Research summaries for self-help, not medical advice.",
                  style="Muted.TLabel").pack(side="left")
        self.lib_try = ttk.Button(foot, text="Try this together", style="Accent.TButton",
                                  command=self._try_note)
        self.lib_try.pack(side="right")
        self._lib_by_id: dict = {}
        self._fill_library()

    def _fill_library(self):
        query = self.lib_search.get().strip()
        notes = self.kb.search(query, k=len(self.kb.notes), min_score=0.5) if query \
            else self.kb.notes
        self.lib_list.delete(*self.lib_list.get_children())
        self._lib_by_id = {}
        for note in notes:
            iid = self.lib_list.insert("", "end",
                                       values=(note.title, self._evidence_level(note.evidence)[0]))
            self._lib_by_id[iid] = note
        children = self.lib_list.get_children()
        if children:
            self.lib_list.selection_set(children[0])
            self._show_note()
        else:
            self._render_note(None)

    def _show_note(self):
        sel = self.lib_list.selection()
        self._render_note(self._lib_by_id.get(sel[0]) if sel else None)

    def _render_note(self, note):
        t = self.lib_text
        t.configure(state="normal")
        t.delete("1.0", "end")
        if note:
            label, color = self._evidence_level(note.evidence)
            t.tag_configure("level", foreground=color)
            t.tag_configure("small", foreground=C["muted"])
            t.insert("end", note.title + "\n", "title")
            if note.evidence:
                t.insert("end", f"Evidence: {note.evidence}\n", "level")
            t.insert("end", "\n" + note.body.strip() + "\n")
            if note.sources:
                t.insert("end", "Sources\n", "head")
                for src in note.sources.split(";"):
                    t.insert("end", f"\u2022 {src.strip()}\n", "small")
        else:
            t.tag_configure("small", foreground=C["muted"])
            t.insert("end", "No topics match that search. Try simpler words, like "
                            "\u201csleep\u201d, \u201clonely\u201d or \u201cstress\u201d.", "small")
        t.configure(state="disabled")
        self.lib_try.configure(text=f"Try this with {self.character.name}")

    def _try_note(self):
        sel = self.lib_list.selection()
        note = self._lib_by_id.get(sel[0]) if sel else None
        if not note or self.busy:
            return
        self.nb.select(0)
        self.entry.delete("1.0", "end")
        self.entry.insert("1.0", f"Can you walk me through \u201c{note.title}\u201d, step by step?")
        self._send()

    # -------------------------------------------------------------- dialogs

    def _show_help(self):
        messagebox.showinfo(
            "Get help now",
            "If you are in danger or thinking about ending your life, please reach out now:\n\n"
            + helplines_text(self.helplines)
            + "\n\nYou can also tell someone you trust how you're feeling.",
        )

    def _delete_all(self):
        if self.busy:
            return
        if not messagebox.askyesno(
            "Delete all my data",
            "This permanently deletes every conversation, journal entry and setting on this "
            "computer. It cannot be undone.\n\nDelete everything?",
            icon="warning",
        ):
            return
        self.vault.wipe()
        messagebox.showinfo("Haven", "All your data has been deleted. Haven will now close.")
        self.destroy()

    def _quit(self):
        self.vault.close()
        self.destroy()


def run():
    HavenApp().mainloop()
