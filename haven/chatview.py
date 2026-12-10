"""Chat area: message bubbles drawn on a canvas, over a wallpaper that stays still
while the messages scroll."""

import tkinter as tk
from tkinter import ttk

from . import themes, wallpapers

FONT = "Segoe UI"
SYMBOL_FONT = "Segoe UI Symbol"
T = themes.current  # live theme colors, read at draw time
CRISIS_BG = "#FCEBE8"
CRISIS_INK = "#7E1D12"
CRISIS_LINE = "#F0C2BA"
TYPING = ["●  ○  ○", "○  ●  ○", "○  ○  ●"]
_DUMMY = (0, 0, 1, 0, 1, 1)


def rounded(x0, y0, x1, y1, r=16):
    """Points for a rounded rectangle (use with create_polygon(..., smooth=True))."""
    r = max(1, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    return [x0 + r, y0, x0 + r, y0, x1 - r, y0, x1 - r, y0, x1, y0, x1, y0 + r,
            x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1, x1 - r, y1, x1 - r, y1,
            x0 + r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y1 - r, x0, y0 + r,
            x0, y0 + r, x0, y0]


class ChatView(tk.Frame):
    SIDE, AVATAR, GAP, TOP = 18, 34, 12, 16
    PADX, PADY, MAXW = 14, 10, 560

    def __init__(self, master):
        super().__init__(master, bd=0, highlightthickness=0)
        self.canvas = tk.Canvas(self, bd=0, highlightthickness=0, yscrollincrement=24,
                                bg=T["bg"])
        self.sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._on_yscroll)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.sb.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.msgs: list[dict] = []
        self.who = {"name": "Haven", "color": "#3F7468", "symbol": "✿"}
        self.wall_id, self.wall_path, self._wall_img = "sage", None, None
        self._cw = self._ch = 0
        self._wall_top = 0.0
        self._total = self.TOP
        self._resize_job = self._typing_job = None
        self._phase = 0
        self._replying = False

        self.canvas.bind("<Configure>", self._on_configure)
        self.canvas.bind("<Enter>", self._bind_wheel)
        self.canvas.bind("<Leave>", self._unbind_wheel)

    # ------------------------------------------------------------ settings

    def set_character(self, name, color, symbol):
        self.who = {"name": name, "color": color, "symbol": symbol}

    def set_theme(self):
        """Redraw with the current theme colors."""
        self.canvas.configure(bg=T["bg"])
        self.render_all()

    def set_wallpaper(self, wall_id, path=None) -> bool:
        """Returns False if a custom picture couldn't be opened (falls back to 'sage')."""
        self.wall_id, self.wall_path = wall_id, path
        return self._draw_wall()

    # ------------------------------------------------------------ messages

    def add(self, kind, text, who=None):
        """kind: 'user', 'assistant', 'crisis' or 'note'."""
        self.msgs.append({"kind": kind, "text": text, "who": dict(who or self.who)})
        self._draw_last(force_bottom=True)

    def clear(self):
        self._stop_typing()
        self._replying = False
        self.msgs = []
        self.canvas.delete("msg")
        self._total = self.TOP
        self._update_region(force_bottom=True)

    def start_typing(self):
        self._replying = True
        self._phase = 0
        self.add("typing", "")
        self._typing_job = self.after(420, self._animate)

    def stream(self, chunk):
        last = self.msgs[-1] if self.msgs else None
        if last and last["kind"] == "typing":
            self._stop_typing()
            last["kind"], last["text"] = "assistant", chunk.lstrip()
        elif last and self._replying and last["kind"] == "assistant":
            last["text"] += chunk
        else:
            self.add("assistant", chunk)
            return
        self._draw_last()

    def replace_reply(self, text):
        last = self.msgs[-1] if self.msgs else None
        if last and self._replying and last["kind"] in ("typing", "assistant"):
            self._stop_typing()
            last["kind"], last["text"] = "assistant", text
            self._draw_last()
        else:
            self.add("assistant", text)

    def end_reply(self):
        self._stop_typing()
        self._replying = False
        if self.msgs and self.msgs[-1]["kind"] == "typing":
            m = self.msgs.pop()
            self.canvas.delete(f"m{len(self.msgs)}")
            self._total = m.get("y", self._total)
            self._update_region()

    def insert_before_typing(self, kind, text):
        """Show something (the crisis card) above the 'typing…' bubble."""
        if self.msgs and self.msgs[-1]["kind"] == "typing":
            typing = self.msgs.pop()
            self.msgs.append({"kind": kind, "text": text, "who": dict(self.who)})
            self.msgs.append(typing)
            self.render_all(force_bottom=True)
        else:
            self.add(kind, text)

    def _animate(self):
        self._typing_job = None
        if self.msgs and self.msgs[-1]["kind"] == "typing":
            self._phase = (self._phase + 1) % len(TYPING)
            self._draw_last()
            self._typing_job = self.after(420, self._animate)

    def _stop_typing(self):
        if self._typing_job:
            self.after_cancel(self._typing_job)
            self._typing_job = None

    # -------------------------------------------------------------- layout

    def render_all(self, force_bottom=False):
        self.canvas.delete("msg")
        y = self.TOP
        if self._cw >= 50:
            for i, m in enumerate(self.msgs):
                m["y"] = y
                y += self._draw(i, m) + self.GAP
        self._total = y
        self._update_region(force_bottom)

    def _draw_last(self, force_bottom=False):
        if self._cw < 50 or not self.msgs:
            return
        i = len(self.msgs) - 1
        m = self.msgs[i]
        if "y" not in m:
            m["y"] = self._total
        self.canvas.delete(f"m{i}")
        self._total = m["y"] + self._draw(i, m) + self.GAP
        self._update_region(force_bottom)

    def _draw(self, i, m) -> int:
        """Draw message i at m['y']; return its height."""
        c, W, y, kind = self.canvas, self._cw, m["y"], m["kind"]
        tags = ("msg", f"m{i}")
        maxw = min(self.MAXW, int(W * 0.72))
        P = self.PADX

        if kind in ("assistant", "typing"):
            who, A, ax = m["who"], self.AVATAR, self.SIDE
            c.create_oval(ax, y, ax + A, y + A, fill=who["color"], outline="", tags=tags)
            c.create_text(ax + A / 2, y + A / 2, text=who["symbol"], fill="white",
                          font=(SYMBOL_FONT, 13), tags=tags)
            x0 = ax + A + 10
            bubble = c.create_polygon(*_DUMMY, smooth=True, fill=T["panel"], outline=T["line"], tags=tags)
            name = c.create_text(x0 + P, y + self.PADY, anchor="nw", text=who["name"],
                                 fill=who["color"], font=(FONT, 9, "bold"), tags=tags)
            nb = c.bbox(name)
            if kind == "typing":
                text, fill = TYPING[self._phase], T["muted"]
            else:
                text, fill = (m["text"] or " "), T["ink"]
            body = c.create_text(x0 + P, nb[3] + 3, anchor="nw", text=text, fill=fill,
                                 width=maxw - 2 * P, font=(FONT, 11), tags=tags)
            bb = c.bbox(body)
            x1, y1 = max(bb[2], nb[2]) + P, bb[3] + self.PADY
            c.coords(bubble, *rounded(x0, y, x1, y1, 16))
            return max(int(y1 - y), A)

        if kind == "user":
            right = W - self.SIDE
            bubble = c.create_polygon(*_DUMMY, smooth=True, fill=m["who"]["color"], outline="",
                                      tags=tags)
            body = c.create_text(right - P, y + self.PADY, anchor="ne", text=m["text"],
                                 fill="white", width=maxw - 2 * P, font=(FONT, 11),
                                 justify="left", tags=tags)
            bb = c.bbox(body)
            c.coords(bubble, *rounded(bb[0] - P, y, right, bb[3] + self.PADY, 16))
            return int(bb[3] + self.PADY - y)

        if kind == "crisis":
            bw = min(W - 2 * self.SIDE, 680)
            x0 = (W - bw) / 2
            bubble = c.create_polygon(*_DUMMY, smooth=True, fill=CRISIS_BG, outline=CRISIS_LINE,
                                      tags=tags)
            title = c.create_text(x0 + 18, y + 14, anchor="nw", text="You're not alone",
                                  fill=CRISIS_INK, font=(FONT, 12, "bold"), tags=tags)
            tb = c.bbox(title)
            body = c.create_text(x0 + 18, tb[3] + 6, anchor="nw", text=m["text"], fill=CRISIS_INK,
                                 width=bw - 36, font=(FONT, 11), tags=tags)
            bb = c.bbox(body)
            c.coords(bubble, *rounded(x0, y, x0 + bw, bb[3] + 14, 14))
            return int(bb[3] + 14 - y)

        # note: small centered pill
        pill = c.create_polygon(*_DUMMY, smooth=True, fill=T["panel"], outline=T["line"], tags=tags)
        t = c.create_text(W / 2, y + 6, anchor="n", text=m["text"], fill=T["muted"], justify="center",
                          width=min(W - 80, 520), font=(FONT, 9), tags=tags)
        bb = c.bbox(t)
        c.coords(pill, *rounded(bb[0] - 12, bb[1] - 5, bb[2] + 12, bb[3] + 5, 12))
        return int(bb[3] + 5 - y)

    def _update_region(self, force_bottom=False):
        c = self.canvas
        at_bottom = c.yview()[1] >= 0.995
        c.configure(scrollregion=(0, 0, max(self._cw, 1), max(self._total + 8, self._ch)))
        if force_bottom or at_bottom:
            c.yview_moveto(1.0)
        self._sync_wall()

    # ----------------------------------------------------------- wallpaper

    def _draw_wall(self) -> bool:
        c = self.canvas
        c.delete("wall")
        if self._cw < 2 or self._ch < 2:
            return True
        ok, img = True, None
        if self.wall_id == "custom":
            img = wallpapers.load_image(self.wall_path, self._cw, self._ch) if self.wall_path else None
            if img is None:
                ok, self.wall_id, self.wall_path = False, "sage", None
        self._wall_img = img  # keep a reference or Tk drops the picture
        wallpapers.draw(c, self._cw, self._ch, self.wall_id, "wall", img)
        c.tag_lower("wall")
        self._wall_top = 0.0
        self._sync_wall()
        return ok

    def _sync_wall(self):
        top = self.canvas.canvasy(0)
        dy = top - self._wall_top
        if dy:
            self.canvas.move("wall", 0, dy)
            self._wall_top = top

    def _on_yscroll(self, first, last):
        self.sb.set(first, last)
        self._sync_wall()

    def _on_configure(self, e):
        if self._resize_job:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(60, self._relayout, e.width, e.height)

    def _relayout(self, w, h):
        self._resize_job = None
        width_changed = w != self._cw
        self._cw, self._ch = w, h
        self._draw_wall()
        if width_changed:
            self.render_all(force_bottom=True)
        else:
            self._update_region()

    # -------------------------------------------------------------- scroll

    def _bind_wheel(self, _e=None):
        self.canvas.bind_all("<MouseWheel>", self._on_wheel)
        self.canvas.bind_all("<Button-4>", lambda _e: self._scroll(-3))
        self.canvas.bind_all("<Button-5>", lambda _e: self._scroll(3))

    def _unbind_wheel(self, _e=None):
        for seq in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.unbind_all(seq)

    def _on_wheel(self, e):
        self._scroll(-3 if e.delta > 0 else 3)

    def _scroll(self, n):
        if self._total > self._ch:
            self.canvas.yview_scroll(n, "units")
