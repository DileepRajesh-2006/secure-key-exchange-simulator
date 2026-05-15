import tkinter as tk
from tkinter import ttk, messagebox
import sympy
from dataclasses import dataclass
from typing import Optional, Dict, List, Tuple
import math
import threading
import time
import random
import colorsys

# ============================================================
# PROFESSIONAL THEME SYSTEM
# ============================================================

THEME = {
    # Backgrounds — layered depth system
    "bg_void":       "#020408",
    "bg_deep":       "#060c14",
    "bg_surface":    "#0b1220",
    "bg_panel":      "#0f1928",
    "bg_card":       "#131f30",
    "bg_elevated":   "#182437",
    "bg_input":      "#1c2a40",
    "bg_highlight":  "#1f3050",

    # Accent palette — cool cyber tones
    "cyan":          "#00e5ff",
    "cyan_dim":      "#0099bb",
    "cyan_ghost":    "#003344",
    "green":         "#00ff9d",
    "green_dim":     "#00aa66",
    "green_ghost":   "#003322",
    "violet":        "#b980ff",
    "violet_dim":    "#7744cc",
    "violet_ghost":  "#220044",
    "amber":         "#ffb300",
    "amber_dim":     "#bb8800",
    "amber_ghost":   "#332200",
    "rose":          "#ff4d7e",
    "rose_dim":      "#bb2255",
    "rose_ghost":    "#330011",

    # Text hierarchy
    "text_bright":   "#f0f6ff",
    "text_primary":  "#c8d8ee",
    "text_secondary":"#7a95b8",
    "text_muted":    "#3d5270",
    "text_ghost":    "#1e2d40",

    # Status
    "success":       "#22ff8f",
    "warning":       "#ffcc00",
    "error":         "#ff3355",
    "info":          "#00ccff",

    # Grid/borders
    "border":        "#162030",
    "border_mid":    "#1e3050",
    "border_bright": "#2a4060",
    "separator":     "#0d1825",
}

# Font stack — monospace for terminal feel
FONT_DISPLAY = ("Courier New", 22, "bold")
FONT_HEADING  = ("Courier New", 11, "bold")
FONT_SUBHEAD  = ("Courier New", 9, "bold")
FONT_BODY     = ("Courier New", 9)
FONT_SMALL    = ("Courier New", 8)
FONT_TINY     = ("Courier New", 7)
FONT_MONO_LG  = ("Courier New", 14, "bold")
FONT_MONO_MD  = ("Courier New", 11, "bold")

# ============================================================
# EASING FUNCTIONS
# ============================================================

def ease_out_cubic(t):
    return 1 - (1 - t) ** 3

def ease_in_out_quad(t):
    return 2*t*t if t < 0.5 else 1 - (-2*t + 2)**2 / 2

def ease_out_expo(t):
    return 1 if t >= 1 else 1 - 2**(-10 * t)

def ease_bounce(t):
    n1, d1 = 7.5625, 2.75
    if t < 1/d1:   return n1*t*t
    elif t < 2/d1: t -= 1.5/d1;  return n1*t*t + 0.75
    elif t < 2.5/d1: t -= 2.25/d1; return n1*t*t + 0.9375
    else:          t -= 2.625/d1; return n1*t*t + 0.984375

# ============================================================
# DATA MODELS
# ============================================================

@dataclass
class DHParameters:
    p: int; g: int; a: int; b: int
    A: Optional[int] = None
    B: Optional[int] = None
    shared_key: Optional[int] = None

@dataclass
class RSAParameters:
    p: int; q: int; e: int = 7
    n: Optional[int] = None
    phi: Optional[int] = None
    d: Optional[int] = None

# ============================================================
# CRYPTO ENGINE
# ============================================================

class CryptoEngine:
    @staticmethod
    def validate_dh(dh):
        if dh.p < 2:             return False, "Prime p must be ≥ 2"
        if dh.g < 2 or dh.g >= dh.p: return False, f"Generator g: 2 ≤ g < p"
        if dh.a <= 0 or dh.b <= 0:   return False, "Private keys must be positive"
        if not sympy.isprime(dh.p):   return False, f"p={dh.p} is not prime"
        return True, ""

    @staticmethod
    def validate_rsa(rsa):
        if not sympy.isprime(rsa.p) or not sympy.isprime(rsa.q):
            return False, "Both p and q must be prime"
        if rsa.p == rsa.q: return False, "p and q must differ"
        if rsa.e < 2:      return False, "Exponent e must be ≥ 2"
        return True, ""

    @staticmethod
    def compute_dh(dh):
        dh.A = pow(dh.g, dh.a, dh.p)
        dh.B = pow(dh.g, dh.b, dh.p)
        dh.shared_key = pow(dh.B, dh.a, dh.p)
        return dh

    @staticmethod
    def compute_rsa(rsa):
        rsa.n   = rsa.p * rsa.q
        rsa.phi = (rsa.p-1) * (rsa.q-1)
        if math.gcd(rsa.e, rsa.phi) != 1:
            return False, f"gcd(e={rsa.e}, φ={rsa.phi}) ≠ 1"
        rsa.d = sympy.mod_inverse(rsa.e, rsa.phi)
        return True, ""

    @staticmethod
    def encrypt(m, e, n): return pow(m, e, n)

    @staticmethod
    def decrypt(c, d, n): return pow(c, d, n)

# ============================================================
# SCANLINE / GRID BACKGROUND CANVAS
# ============================================================

class GridBackground(tk.Canvas):
    """Animated cyber-grid with scanline sweep and floating nodes"""

    def __init__(self, parent, w=1440, h=900, **kw):
        super().__init__(parent, width=w, height=h,
                         bg=THEME["bg_void"], highlightthickness=0, **kw)
        self.W, self.H = w, h
        self.running   = True
        self.scan_y    = 0
        self.nodes     = []
        self.pulse_t   = 0
        self._draw_static_grid()
        self._init_nodes()
        self._animate()

    def _draw_static_grid(self):
        step = 60
        col  = THEME["text_ghost"]
        # Vertical lines
        for x in range(0, self.W + step, step):
            self.create_line(x, 0, x, self.H, fill=col, width=1, tags="grid")
        # Horizontal lines
        for y in range(0, self.H + step, step):
            self.create_line(0, y, self.W, y, fill=col, width=1, tags="grid")
        # Corner accent
        corner_col = THEME["cyan_ghost"]
        for sz in [20, 40, 60]:
            self.create_rectangle(sz, sz, self.W-sz, self.H-sz,
                                  outline=corner_col, width=1, dash=(3,9), tags="grid")

    def _init_nodes(self):
        colors = [THEME["cyan"], THEME["green"], THEME["violet"], THEME["amber"]]
        for _ in range(28):
            x  = random.uniform(60, self.W-60)
            y  = random.uniform(60, self.H-60)
            r  = random.uniform(1.5, 4)
            dx = random.uniform(-0.4, 0.4) or 0.2
            dy = random.uniform(-0.4, 0.4) or 0.2
            c  = random.choice(colors)
            oid = self.create_oval(x-r,y-r,x+r,y+r, fill=c, outline="", tags="node")
            # Connection line placeholders
            self.nodes.append({"x":x,"y":y,"r":r,"dx":dx,"dy":dy,"c":c,"id":oid,"t":random.uniform(0,6.28)})

    def _animate(self):
        if not self.running: return
        try:
            self.pulse_t += 0.04
            # Move nodes
            for p in self.nodes:
                p["t"] += 0.02
                p["x"] += p["dx"] + math.sin(p["t"]) * 0.15
                p["y"] += p["dy"] + math.cos(p["t"]) * 0.15
                if p["x"] < 30 or p["x"] > self.W-30: p["dx"] *= -1
                if p["y"] < 30 or p["y"] > self.H-30: p["dy"] *= -1
                r = p["r"]
                self.coords(p["id"], p["x"]-r, p["y"]-r, p["x"]+r, p["y"]+r)

            # Draw inter-node connections when close
            self.delete("conn")
            for i, a in enumerate(self.nodes):
                for b in self.nodes[i+1:]:
                    d = math.hypot(a["x"]-b["x"], a["y"]-b["y"])
                    if d < 120:
                        alpha = int(60 * (1 - d/120))
                        # approximate transparency via color blending
                        col = THEME["text_ghost"]
                        self.create_line(a["x"],a["y"],b["x"],b["y"],
                                         fill=col, width=1, tags="conn")

            # Scanline sweep
            self.delete("scan")
            sy = self.scan_y % self.H
            self.create_line(0, sy, self.W, sy,
                             fill=THEME["cyan_ghost"], width=2, tags="scan")
            self.create_line(0, (sy+3)%self.H, self.W, (sy+3)%self.H,
                             fill=THEME["text_ghost"], width=1, tags="scan")
            self.scan_y += 1.5

            self.after(25, self._animate)
        except tk.TclError:
            pass

    def stop(self): self.running = False

# ============================================================
# HEX BADGE WIDGET
# ============================================================

class HexBadge(tk.Canvas):
    """Hexagonal badge with pulsing border"""
    def __init__(self, parent, text, color, size=56, **kw):
        super().__init__(parent, width=size, height=size,
                         bg=THEME["bg_panel"], highlightthickness=0, **kw)
        self.color = color
        self.text  = text
        self.size  = size
        self.pulse = 0
        self.dir   = 1
        self._draw()
        self._pulse_anim()

    def _hex_pts(self, cx, cy, r, rot=0):
        pts = []
        for i in range(6):
            angle = math.radians(60*i + rot)
            pts += [cx + r*math.cos(angle), cy + r*math.sin(angle)]
        return pts

    def _draw(self, pulse=0):
        self.delete("all")
        cx = cy = self.size/2
        r  = self.size/2 - 3
        # Outer glow polygon
        if pulse > 0:
            rg = r + pulse * 4
            pts = self._hex_pts(cx, cy, rg, 30)
            self.create_polygon(pts, fill=self.color, outline="", stipple="gray12")
        # Fill hex
        pts = self._hex_pts(cx, cy, r-1, 30)
        self.create_polygon(pts, fill=THEME["bg_elevated"], outline=self.color, width=1.5)
        # Inner hex
        pts2 = self._hex_pts(cx, cy, r*0.6, 30)
        self.create_polygon(pts2, fill=THEME["bg_card"], outline=THEME["border_mid"], width=1)
        # Text
        self.create_text(cx, cy, text=self.text, font=("Courier New", 7, "bold"), fill=self.color)

    def _pulse_anim(self):
        try:
            self.pulse += self.dir * 0.08
            if self.pulse > 1: self.dir = -1
            if self.pulse < 0: self.dir = 1
            self._draw(self.pulse)
            self.after(50, self._pulse_anim)
        except tk.TclError: pass

# ============================================================
# NEON ENTRY WIDGET
# ============================================================

class NeonEntry(tk.Frame):
    def __init__(self, parent, label, default, accent=None, **kw):
        super().__init__(parent, bg=THEME["bg_panel"], **kw)
        self.accent = accent or THEME["cyan"]
        self._focused = False
        self._build(label, default)

    def _build(self, label, default):
        # Label row
        lbl_frame = tk.Frame(self, bg=THEME["bg_panel"])
        lbl_frame.pack(fill="x")
        tk.Label(lbl_frame, text="  " + label, font=FONT_SMALL,
                 bg=THEME["bg_panel"], fg=THEME["text_secondary"]).pack(side="left")

        # Animated border canvas
        self.border_cv = tk.Canvas(self, height=38, bg=THEME["bg_panel"],
                                   highlightthickness=0)
        self.border_cv.pack(fill="x", pady=(1, 0))

        # Real entry inside canvas
        self.entry = tk.Entry(self, font=("Courier New", 10),
                              bg=THEME["bg_input"], fg=self.accent,
                              insertbackground=self.accent,
                              relief="flat", borderwidth=0,
                              selectbackground=self.accent,
                              selectforeground=THEME["bg_void"])
        self.entry.insert(0, default)

        self.border_cv.create_window(2, 2, anchor="nw", window=self.entry,
                                     width=999, height=34)
        self.border_cv.bind("<Configure>", self._redraw_border)
        self.entry.bind("<FocusIn>",  self._on_focus)
        self.entry.bind("<FocusOut>", self._off_focus)
        self._redraw_border()

    def _redraw_border(self, e=None):
        w = self.border_cv.winfo_width() or 240
        h = 38
        self.border_cv.delete("border")
        col  = self.accent if self._focused else THEME["border_mid"]
        wid  = 2 if self._focused else 1
        # Clip corners
        inset = 3
        pts = [inset,0, w-inset,0, w,inset, w,h-inset, w-inset,h,
               inset,h, 0,h-inset, 0,inset]
        self.border_cv.create_polygon(pts, fill=THEME["bg_input"],
                                      outline=col, width=wid, tags="border")
        # Corner accents
        if self._focused:
            sz = 6
            for ax,ay in [(0,0),(w,0),(0,h),(w,h)]:
                self.border_cv.create_line(ax,ay, ax+sz*(1 if ax==0 else -1), ay,
                                           fill=self.accent, width=2, tags="border")
                self.border_cv.create_line(ax,ay, ax, ay+sz*(1 if ay==0 else -1),
                                           fill=self.accent, width=2, tags="border")
        self.border_cv.create_window(2, 2, anchor="nw", window=self.entry,
                                     width=w-4, height=34)

    def _on_focus(self, e=None):
        self._focused = True
        self._redraw_border()

    def _off_focus(self, e=None):
        self._focused = False
        self._redraw_border()

    def get(self): return self.entry.get()

# ============================================================
# ANIMATED HOLOGRAPHIC BUTTON
# ============================================================

class HoloButton(tk.Canvas):
    """Holographic-style animated button with sweep fill and corner accents"""
    def __init__(self, parent, text, command, color, w=260, h=46, **kw):
        super().__init__(parent, width=w, height=h,
                         bg=THEME["bg_panel"], highlightthickness=0, **kw)
        self.cmd   = command
        self.color = color
        self.txt   = text
        self.W, self.H = w, h
        self._fill  = 0.0
        self._anim  = None
        self._click_anim = 0
        self._draw()
        self.bind("<Enter>",    self._hover_in)
        self.bind("<Leave>",    self._hover_out)
        self.bind("<Button-1>", self._click)
        self.bind("<ButtonRelease-1>", self._click_up)

    def _draw(self, fill=0.0, click=0):
        self.delete("all")
        w, h = self.W, self.H
        inset = 2
        # Background
        self.create_rectangle(0, 0, w, h, fill=THEME["bg_void"], outline="")
        # Sweep fill (left → right)
        if fill > 0.01:
            fw = int(w * fill)
            self.create_rectangle(inset, inset, fw, h-inset,
                                  fill=self.color, outline="")
        # Click flash
        if click > 0:
            alpha_col = self.color
            self.create_rectangle(inset, inset, w-inset, h-inset,
                                  fill=alpha_col, outline="", stipple="gray50")
        # Border with clipped corners
        c = 5
        pts = [c,0, w-c,0, w,c, w,h-c, w-c,h, c,h, 0,h-c, 0,c]
        border_col = self.color if fill > 0.01 else THEME["border_mid"]
        self.create_polygon(pts, fill="", outline=border_col, width=1.5)
        # Corner accents
        sz = 8
        accent_col = THEME["bg_void"] if fill > 0.5 else self.color
        for ax,ay,sx,sy in [(0,0,1,1),(w,0,-1,1),(0,h,1,-1),(w,h,-1,-1)]:
            self.create_line(ax,ay, ax+sx*sz,ay, fill=accent_col, width=2)
            self.create_line(ax,ay, ax,ay+sy*sz, fill=accent_col, width=2)
        # Text
        txt_col = THEME["bg_void"] if fill > 0.5 else self.color
        self.create_text(w//2, h//2, text=self.txt,
                         font=("Courier New", 9, "bold"), fill=txt_col)
        # Scanning line on hover
        if fill > 0.05:
            scan_x = int(w * fill)
            self.create_line(scan_x, inset, scan_x, h-inset,
                             fill=THEME["text_bright"], width=1)

    def _hover_in(self, e):
        if self._anim: self.after_cancel(self._anim)
        self._run_fill(self._fill, 1.0)

    def _hover_out(self, e):
        if self._anim: self.after_cancel(self._anim)
        self._run_fill(self._fill, 0.0)

    def _run_fill(self, start, end, step=0, steps=16):
        t = step / steps
        self._fill = start + (end - start) * ease_out_cubic(t)
        self._draw(self._fill)
        if step < steps:
            self._anim = self.after(12, lambda: self._run_fill(start, end, step+1, steps))

    def _click(self, e):
        self._click_anim = 1
        self._draw(self._fill, 1)
        self.after(80, lambda: self._draw(self._fill, 0))

    def _click_up(self, e):
        if self.cmd: self.cmd()

# ============================================================
# LIVE WAVEFORM PANEL
# ============================================================

class WaveformPanel(tk.Canvas):
    """Animated oscilloscope-style waveform — decorative header element"""
    def __init__(self, parent, w=400, h=40, color=None, **kw):
        super().__init__(parent, width=w, height=h,
                         bg=THEME["bg_panel"], highlightthickness=0, **kw)
        self.W, self.H = w, h
        self.color = color or THEME["cyan"]
        self.t     = 0
        self.running = True
        self._draw()

    def _draw(self):
        if not self.running: return
        try:
            self.delete("all")
            pts = []
            for x in range(0, self.W, 2):
                fx = x / self.W
                y  = (self.H/2 +
                      math.sin(fx * 8 + self.t) * 6 +
                      math.sin(fx * 20 + self.t * 1.7) * 3 +
                      math.sin(fx * 3 + self.t * 0.5) * 8)
                pts += [x, y]
            if len(pts) >= 4:
                self.create_line(pts, fill=self.color, width=1.5, smooth=True)
                # Reflection / ghost
                ghost_pts = [pts[i] if i%2==0 else self.H - pts[i] + self.H/2
                             for i in range(len(pts))]
                self.create_line(ghost_pts, fill=THEME["text_ghost"],
                                 width=1, smooth=True)
            self.t += 0.07
            self.after(25, self._draw)
        except tk.TclError: pass

    def stop(self): self.running = False

# ============================================================
# COMMUNICATION FLOW DIAGRAM (UPGRADED)
# ============================================================

class FlowDiagram(tk.Canvas):
    """Animated Alice ↔ Network ↔ Bob with particle packets"""

    NODES = [
        (80,  72, "ALICE", THEME["cyan"]),
        (340, 72, "EVE",   THEME["rose"]),
        (600, 72, "BOB",   THEME["green"]),
    ]

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=THEME["bg_card"], highlightthickness=0, **kw)
        self.packets = []
        self.running = True
        self._draw_base()
        self._animate_packets()

    def _draw_base(self):
        self.delete("base")
        w, h = 680, 160

        # Background grid
        for gx in range(0, w, 40):
            self.create_line(gx, 0, gx, h, fill=THEME["border"], width=1, tags="base")
        for gy in range(0, h, 40):
            self.create_line(0, gy, w, gy, fill=THEME["border"], width=1, tags="base")

        # Connection lines
        for x1, x2 in [(116, 304), (376, 564)]:
            # Dashed channel
            self.create_line(x1, 72, x2, 72, fill=THEME["border_mid"],
                             width=2, dash=(6,4), tags="base")
            # Labels
            mid = (x1+x2)//2
            self.create_text(mid, 50, text="encrypted channel",
                             fill=THEME["text_muted"], font=FONT_TINY, tags="base")

        # Node hexagons
        for x, y, label, color in self.NODES:
            r = 36
            # Outer ring
            self.create_oval(x-r-4, y-r-4, x+r+4, y+r+4,
                             outline=color, width=1,
                             fill=THEME["bg_surface"], dash=(4,4), tags="base")
            # Main circle
            self.create_oval(x-r, y-r, x+r, y+r,
                             fill=THEME["bg_elevated"], outline=color, width=2, tags="base")
            # Inner circle
            self.create_oval(x-r+8, y-r+8, x+r-8, y+r-8,
                             fill=THEME["bg_card"], outline=THEME["border_mid"],
                             width=1, tags="base")
            # Label
            self.create_text(x, y-4, text=label,
                             fill=color, font=("Courier New", 7, "bold"), tags="base")
            # Role sub-label
            roles = {"ALICE": "sender", "EVE": "network", "BOB": "receiver"}
            self.create_text(x, y+10, text=roles.get(label,""),
                             fill=THEME["text_muted"], font=FONT_TINY, tags="base")

    def shoot_packet(self, x0, x1, y_off, color, label="", speed=18):
        """Spawn an animated data packet with trail"""
        total = 50
        dx    = (x1 - x0) / total
        pid   = self.create_oval(x0-6, 72+y_off-6, x0+6, 72+y_off+6,
                                 fill=color, outline=THEME["text_bright"], width=1)
        trail_ids = []
        # Create trail segments
        for t in range(4):
            tid = self.create_oval(x0-3, 72+y_off-3, x0+3, 72+y_off+3,
                                   fill=THEME["text_ghost"], outline="")
            trail_ids.append(tid)

        lbl_id = self.create_text(x0, 72+y_off-18, text=label,
                                  fill=color, font=FONT_TINY)

        prev_positions = [(x0, 72+y_off)] * 4

        def step(i):
            if i > total:
                self.delete(pid); self.delete(lbl_id)
                for tid in trail_ids: self.delete(tid)
                return
            cx = x0 + dx * i
            cy = 72 + y_off
            # Ease
            prog = ease_out_expo(i/total) if i < total else 1
            cx   = x0 + (x1-x0) * prog

            self.coords(pid, cx-6, cy-6, cx+6, cy+6)
            self.coords(lbl_id, cx, cy-18)

            # Trail
            prev_positions.pop()
            prev_positions.insert(0, (cx, cy))
            for t_i, (px, py) in enumerate(prev_positions):
                r = max(1, 4 - t_i)
                self.coords(trail_ids[t_i], px-r, py-r, px+r, py+r)

            self.after(speed, lambda: step(i+1))

        step(1)

    def _animate_packets(self):
        """Continuously animate random ambient packets"""
        if not self.running: return
        try:
            # Random ambient network traffic
            def fire():
                if not self.running: return
                x0, x1 = random.choice([(116,304),(304,116),(376,564),(564,376)])
                self.shoot_packet(x0, x1, random.choice([-8,0,8]),
                                  THEME["text_ghost"], "", speed=25)
                self.after(random.randint(800, 2400), fire)
            fire()
        except tk.TclError: pass

    def animate_dh(self):
        self.after(0,    lambda: self.shoot_packet(116, 304, -12, THEME["cyan"], "A=gᵃ mod p"))
        self.after(350,  lambda: self.shoot_packet(304, 564, -12, THEME["cyan"], "A=gᵃ mod p"))
        self.after(700,  lambda: self.shoot_packet(564, 376,  12, THEME["green"],"B=gᵇ mod p"))
        self.after(1050, lambda: self.shoot_packet(376, 116,  12, THEME["green"],"B=gᵇ mod p"))

    def animate_rsa(self):
        self.after(0,    lambda: self.shoot_packet(116, 564, -10, THEME["amber"], "C=Mᵉ mod n", 14))
        self.after(750,  lambda: self.shoot_packet(564, 116,  10, THEME["violet"],"M=Cᵈ mod n", 14))

    def stop(self): self.running = False

# ============================================================
# RESULT METRIC CARD — Odometer-style animation
# ============================================================

class MetricCard(tk.Frame):
    def __init__(self, parent, title, accent, **kw):
        super().__init__(parent, bg=THEME["bg_card"], **kw)
        self.accent = accent
        self._target = None
        self._current = 0
        self._build(title)

    def _build(self, title):
        # Top accent bar
        tk.Frame(self, bg=self.accent, height=2).pack(fill="x")
        body = tk.Frame(self, bg=THEME["bg_card"])
        body.pack(fill="both", expand=True, padx=14, pady=10)

        # Icon + title row
        top = tk.Frame(body, bg=THEME["bg_card"])
        top.pack(fill="x")
        self.dot = tk.Canvas(top, width=8, height=8,
                             bg=THEME["bg_card"], highlightthickness=0)
        self.dot.pack(side="left", pady=4)
        self.dot.create_oval(0,0,8,8, fill=self.accent, outline="")
        tk.Label(top, text=title, font=FONT_TINY,
                 bg=THEME["bg_card"], fg=THEME["text_secondary"]).pack(side="left", padx=4)

        # Value
        self.val_lbl = tk.Label(body, text="——", font=("Courier New", 22, "bold"),
                                bg=THEME["bg_card"], fg=self.accent)
        self.val_lbl.pack(anchor="w", pady=(2,0))
        # Sub-label
        self.sub_lbl = tk.Label(body, text="awaiting computation",
                                font=FONT_TINY, bg=THEME["bg_card"],
                                fg=THEME["text_muted"])
        self.sub_lbl.pack(anchor="w")

    def set_value(self, val, sub=""):
        self.sub_lbl.configure(text=sub or "computed")
        try:
            final = int(val)
            self._odometer(0, final, steps=30)
        except (ValueError, TypeError):
            self.val_lbl.configure(text=str(val))

    def _odometer(self, cur, final, steps, step=0):
        if step >= steps:
            self.val_lbl.configure(text=str(final))
            return
        t = ease_out_expo(step / steps)
        cur_val = int(t * final)
        # Add some flickering digits for realism
        if step < steps - 3:
            noise = random.randint(-final//10, final//10) if final > 10 else 0
            display = max(0, min(final, cur_val + noise))
        else:
            display = cur_val
        self.val_lbl.configure(text=str(display))
        self.after(22, lambda: self._odometer(cur, final, steps, step+1))

    def reset(self):
        self.val_lbl.configure(text="——")
        self.sub_lbl.configure(text="awaiting computation")

# ============================================================
# PARAMETERS TABLE — Row slide-in animation
# ============================================================

class ParamsTable(tk.Frame):
    def __init__(self, parent, title, accent, **kw):
        super().__init__(parent, bg=THEME["bg_panel"], **kw)
        self.accent = accent
        self._rows  = []
        self._build(title)

    def _build(self, title):
        # Header stripe
        h = tk.Frame(self, bg=THEME["bg_elevated"], height=30)
        h.pack(fill="x")
        h.pack_propagate(False)
        # Title left
        tk.Label(h, text=f"  {title}", font=FONT_SUBHEAD,
                 bg=THEME["bg_elevated"], fg=self.accent).pack(side="left", pady=5)
        # Count badge
        self.count_lbl = tk.Label(h, text="0 params",
                                  font=FONT_TINY, bg=THEME["bg_elevated"],
                                  fg=THEME["text_muted"])
        self.count_lbl.pack(side="right", padx=10)
        # Body
        self.body = tk.Frame(self, bg=THEME["bg_panel"])
        self.body.pack(fill="both", expand=True, padx=4, pady=4)

    def clear(self):
        for w in self.body.winfo_children(): w.destroy()
        self._rows = []
        self.count_lbl.configure(text="0 params")

    def add_row(self, key, val, delay=0):
        def _add():
            idx = len(self._rows)
            bg  = THEME["bg_input"] if idx % 2 == 0 else THEME["bg_panel"]
            row = tk.Frame(self.body, bg=bg)
            row.pack(fill="x", pady=1)
            # Key
            tk.Label(row, text=f"  {key}", font=FONT_SMALL,
                     bg=bg, fg=THEME["text_secondary"],
                     width=22, anchor="w", pady=4).pack(side="left")
            # Separator
            tk.Frame(row, bg=THEME["border"], width=1).pack(side="left", fill="y")
            # Value
            tk.Label(row, text=str(val), font=("Courier New", 9, "bold"),
                     bg=bg, fg=self.accent, padx=10).pack(side="right")
            self._rows.append(row)
            self.count_lbl.configure(text=f"{len(self._rows)} params")

            # Slide-in effect: animate row height
            row.configure(height=0)
            def expand(step=0, maxh=26):
                h = int(maxh * ease_bounce(step/12))
                row.configure(height=max(1, h))
                if step < 12:
                    row.after(18, lambda: expand(step+1))
                else:
                    row.pack_propagate(True)
            expand()

        if delay:
            self.after(int(delay * 1000), _add)
        else:
            _add()

# ============================================================
# LOG PANEL — Typewriter output with syntax coloring
# ============================================================

class LogPanel(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=THEME["bg_panel"], **kw)
        self._build()

    def _build(self):
        # Header bar
        hdr = tk.Frame(self, bg=THEME["bg_elevated"], height=32)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        # Terminal dots
        dot_frame = tk.Frame(hdr, bg=THEME["bg_elevated"])
        dot_frame.pack(side="left", padx=10, pady=8)
        for col in [THEME["rose"], THEME["amber"], THEME["green"]]:
            c = tk.Canvas(dot_frame, width=10, height=10,
                          bg=THEME["bg_elevated"], highlightthickness=0)
            c.pack(side="left", padx=2)
            c.create_oval(1,1,9,9, fill=col, outline="")
        tk.Label(hdr, text="EXECUTION LOG  —  STEP-BY-STEP TRACE",
                 font=FONT_SUBHEAD, bg=THEME["bg_elevated"],
                 fg=THEME["text_secondary"]).pack(side="left", padx=4)
        # Blinking cursor indicator
        self.cursor_lbl = tk.Label(hdr, text="●", font=FONT_SMALL,
                                   bg=THEME["bg_elevated"], fg=THEME["green"])
        self.cursor_lbl.pack(side="right", padx=12)
        self._blink()

        # Text area
        self.text = tk.Text(self, font=("Courier New", 9),
                            bg=THEME["bg_surface"], fg=THEME["text_primary"],
                            insertbackground=THEME["cyan"],
                            relief="flat", borderwidth=0,
                            wrap="word", padx=14, pady=8,
                            selectbackground=THEME["cyan"],
                            selectforeground=THEME["bg_void"],
                            spacing1=2, spacing3=2)

        sb = tk.Scrollbar(self, orient="vertical", command=self.text.yview,
                          bg=THEME["bg_panel"], troughcolor=THEME["bg_surface"],
                          width=8)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)

        # Tags
        cfg = self.text.tag_config
        cfg("section",  foreground=THEME["cyan"],   font=("Courier New", 10, "bold"))
        cfg("step",     foreground=THEME["cyan_dim"],font=("Courier New", 9, "bold"))
        cfg("formula",  foreground=THEME["amber"])
        cfg("value",    foreground=THEME["green"],   font=("Courier New", 9, "bold"))
        cfg("success",  foreground=THEME["success"], font=("Courier New", 9, "bold"))
        cfg("error",    foreground=THEME["error"],   font=("Courier New", 9, "bold"))
        cfg("muted",    foreground=THEME["text_muted"])
        cfg("violet",   foreground=THEME["violet"])
        cfg("dim",      foreground=THEME["text_ghost"])

        self.text.configure(state="disabled")

    def _blink(self):
        try:
            cur = self.cursor_lbl.cget("fg")
            nxt = THEME["green"] if cur == THEME["bg_elevated"] else THEME["bg_elevated"]
            self.cursor_lbl.configure(fg=nxt)
            self.after(600, self._blink)
        except tk.TclError: pass

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

    def write(self, text, tag="", delay=0):
        def _insert():
            self.text.configure(state="normal")
            self.text.insert("end", text, tag)
            self.text.see("end")
            self.text.configure(state="disabled")
        if delay:
            self.after(int(delay * 1000), _insert)
        else:
            _insert()

# ============================================================
# STATUS INDICATOR
# ============================================================

class StatusBar(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=THEME["bg_elevated"], height=26, **kw)
        self._build()
        self._orbit_t = 0
        self._orbit_running = False

    def _build(self):
        self.pack_propagate(False)
        # Left: status dot + text
        left = tk.Frame(self, bg=THEME["bg_elevated"])
        left.pack(side="left", padx=14)
        self.dot = tk.Canvas(left, width=10, height=10,
                             bg=THEME["bg_elevated"], highlightthickness=0)
        self.dot.pack(side="left", pady=8)
        self.status_lbl = tk.Label(left, text="READY", font=FONT_SUBHEAD,
                                   bg=THEME["bg_elevated"], fg=THEME["success"])
        self.status_lbl.pack(side="left", padx=6)

        # Right: version / info
        tk.Label(self, text="DH-2048 + RSA-4096 // EDUCATIONAL SIMULATION",
                 font=FONT_TINY, bg=THEME["bg_elevated"],
                 fg=THEME["text_muted"]).pack(side="right", padx=14)

        self._update_dot(THEME["success"])

    def _update_dot(self, col):
        self.dot.delete("all")
        self.dot.create_oval(1,1,9,9, fill=col, outline=col)

    def set_status(self, text, color):
        self._update_dot(color)
        self.status_lbl.configure(text=text, fg=color)

# ============================================================
# MAIN APPLICATION
# ============================================================

class SecureKeyExchangePro:
    def __init__(self, root):
        self.root = root
        root.title("SECURE KEY EXCHANGE  ⬡  PROFESSIONAL SIMULATOR")
        root.geometry("1440x900")
        root.configure(bg=THEME["bg_void"])
        root.resizable(False, False)
        self.engine = CryptoEngine()
        self._build()

    # ── UI CONSTRUCTION ──────────────────────────────────────

    def _build(self):
        # Full-window grid background
        self.bg = GridBackground(self.root, 1440, 900)
        self.bg.place(x=0, y=0)

        # Main overlay (translucent via bg match)
        self.main = tk.Frame(self.root, bg=THEME["bg_void"])
        self.main.place(x=0, y=0, width=1440, height=900)

        self._build_header()
        self._build_status()
        self._build_body()

    def _build_header(self):
        hdr = tk.Frame(self.main, bg=THEME["bg_panel"], height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        # Bottom border line
        tk.Frame(hdr, bg=THEME["cyan"], height=1).pack(side="bottom", fill="x")

        inner = tk.Frame(hdr, bg=THEME["bg_panel"])
        inner.pack(expand=True)

        # Icon hex
        icon_cv = tk.Canvas(inner, width=36, height=36,
                            bg=THEME["bg_panel"], highlightthickness=0)
        icon_cv.pack(side="left", padx=(0,12))
        pts = []
        for i in range(6):
            a = math.radians(60*i+30)
            pts += [18+15*math.cos(a), 18+15*math.sin(a)]
        icon_cv.create_polygon(pts, fill=THEME["cyan_ghost"], outline=THEME["cyan"], width=2)
        icon_cv.create_text(18, 18, text="⬡", font=("Courier New",10,"bold"),
                             fill=THEME["cyan"])

        # Title
        tk.Label(inner, text="SECURE KEY EXCHANGE",
                 font=("Courier New", 20, "bold"),
                 bg=THEME["bg_panel"], fg=THEME["text_bright"]).pack(side="left")
        tk.Label(inner, text="  SIMULATOR  v2.0",
                 font=("Courier New", 14),
                 bg=THEME["bg_panel"], fg=THEME["text_muted"]).pack(side="left")

        # Waveform decoration
        wf = WaveformPanel(inner, w=180, h=36, color=THEME["cyan"])
        wf.pack(side="left", padx=20)

        # Badges
        for badge_text, bg_col, fg_col in [
            (" DH ", THEME["cyan_ghost"],    THEME["cyan"]),
            (" RSA ", THEME["violet_ghost"], THEME["violet"]),
            (" AES ", THEME["green_ghost"],  THEME["green"]),
        ]:
            tk.Label(inner, text=badge_text, font=FONT_SUBHEAD,
                     bg=bg_col, fg=fg_col, padx=8, pady=2,
                     relief="flat").pack(side="left", padx=3)

    def _build_status(self):
        self.statusbar = StatusBar(self.main)
        self.statusbar.pack(fill="x", side="bottom")
        tk.Frame(self.main, bg=THEME["border"], height=1).pack(side="bottom", fill="x")

    def _build_body(self):
        body = tk.Frame(self.main, bg=THEME["bg_void"])
        body.pack(fill="both", expand=True, padx=14, pady=10)

        # Left sidebar
        left = tk.Frame(body, bg=THEME["bg_void"], width=280)
        left.pack(side="left", fill="y", padx=(0, 10))
        left.pack_propagate(False)
        self._build_sidebar(left)

        # Center
        center = tk.Frame(body, bg=THEME["bg_void"])
        center.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self._build_center(center)

        # Right
        right = tk.Frame(body, bg=THEME["bg_void"], width=298)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        self._build_right(right)

    def _build_sidebar(self, parent):
        # DH section
        dh_panel = tk.Frame(parent, bg=THEME["bg_panel"])
        dh_panel.pack(fill="x", pady=(0, 10))
        tk.Frame(dh_panel, bg=THEME["cyan"], height=2).pack(fill="x")

        hdr = tk.Frame(dh_panel, bg=THEME["bg_elevated"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="  DIFFIE-HELLMAN KEY EXCHANGE",
                 font=FONT_SUBHEAD, bg=THEME["bg_elevated"], fg=THEME["cyan"],
                 pady=6).pack(side="left")

        self.dh_entries = {}
        for label, key, dflt in [
            ("Prime modulus  p", "p_dh", "23"),
            ("Generator  g",     "g_dh", "5"),
            ("Alice private  a", "a_dh", "6"),
            ("Bob private  b",   "b_dh", "15"),
        ]:
            e = NeonEntry(dh_panel, label, dflt, accent=THEME["cyan"])
            e.pack(fill="x", padx=12, pady=4)
            self.dh_entries[key] = e
        tk.Frame(dh_panel, height=8, bg=THEME["bg_panel"]).pack()

        # RSA section
        rsa_panel = tk.Frame(parent, bg=THEME["bg_panel"])
        rsa_panel.pack(fill="x", pady=(0, 10))
        tk.Frame(rsa_panel, bg=THEME["violet"], height=2).pack(fill="x")

        hdr2 = tk.Frame(rsa_panel, bg=THEME["bg_elevated"])
        hdr2.pack(fill="x")
        tk.Label(hdr2, text="  RSA ASYMMETRIC ENCRYPTION",
                 font=FONT_SUBHEAD, bg=THEME["bg_elevated"], fg=THEME["violet"],
                 pady=6).pack(side="left")

        self.rsa_entries = {}
        for label, key, dflt in [
            ("Prime  p",    "p_rsa", "11"),
            ("Prime  q",    "q_rsa", "13"),
            ("Exponent  e", "e_rsa", "7"),
        ]:
            e = NeonEntry(rsa_panel, label, dflt, accent=THEME["violet"])
            e.pack(fill="x", padx=12, pady=4)
            self.rsa_entries[key] = e
        tk.Frame(rsa_panel, height=8, bg=THEME["bg_panel"]).pack()

        # Message to encrypt
        msg_panel = tk.Frame(parent, bg=THEME["bg_panel"])
        msg_panel.pack(fill="x", pady=(0, 10))
        tk.Frame(msg_panel, bg=THEME["amber"], height=2).pack(fill="x")
        hdr3 = tk.Frame(msg_panel, bg=THEME["bg_elevated"])
        hdr3.pack(fill="x")
        tk.Label(hdr3, text="  PLAINTEXT MESSAGE (override)",
                 font=FONT_SUBHEAD, bg=THEME["bg_elevated"], fg=THEME["amber"],
                 pady=6).pack(side="left")
        self.msg_entry = NeonEntry(msg_panel, "Override (leave blank = DH key)", "",
                                   accent=THEME["amber"])
        self.msg_entry.pack(fill="x", padx=12, pady=6)
        tk.Frame(msg_panel, height=4, bg=THEME["bg_panel"]).pack()

        # Buttons
        btns = tk.Frame(parent, bg=THEME["bg_void"])
        btns.pack(fill="x", pady=8)
        self.run_btn = HoloButton(btns, "▶  RUN SIMULATION",
                                  self._run, THEME["green"], w=280, h=50)
        self.run_btn.pack(fill="x")
        tk.Frame(btns, height=6, bg=THEME["bg_void"]).pack()
        self.reset_btn = HoloButton(btns, "⟳  RESET ALL",
                                    self._reset, THEME["text_muted"], w=280, h=38)
        self.reset_btn.pack(fill="x")
        tk.Frame(btns, height=6, bg=THEME["bg_void"]).pack()
        self.rand_btn = HoloButton(btns, "⚡  RANDOMIZE INPUTS",
                                   self._randomize, THEME["amber"], w=280, h=38)
        self.rand_btn.pack(fill="x")

    def _build_center(self, parent):
        # Flow diagram card
        diag = tk.Frame(parent, bg=THEME["bg_card"])
        diag.pack(fill="x", pady=(0, 10))
        tk.Frame(diag, bg=THEME["amber"], height=2).pack(fill="x")
        hdr = tk.Frame(diag, bg=THEME["bg_elevated"])
        hdr.pack(fill="x")
        tk.Label(hdr, text="  ALICE  ⟷  NETWORK  ⟷  BOB   COMMUNICATION FLOW",
                 font=FONT_SUBHEAD, bg=THEME["bg_elevated"], fg=THEME["amber"],
                 pady=6).pack(side="left")

        self.flow = FlowDiagram(diag, width=680, height=160)
        self.flow.pack(padx=10, pady=(4, 10))

        # Log panel
        self.log = LogPanel(parent)
        self.log.pack(fill="both", expand=True)

    def _build_right(self, parent):
        # Metric cards
        self.cards = {}
        for title, accent, sub in [
            ("DH Shared Key",     THEME["cyan"],   "K = Bᵃ mod p"),
            ("RSA Ciphertext C",  THEME["amber"],  "C = Mᵉ mod n"),
            ("RSA Decrypted M",   THEME["green"],  "M = Cᵈ mod n"),
        ]:
            c = MetricCard(parent, title, accent)
            c.pack(fill="x", pady=(0, 6))
            c.sub_lbl.configure(text=sub)
            self.cards[title] = c

        tk.Frame(parent, bg=THEME["border"], height=1).pack(fill="x", pady=4)

        # Tables
        self.dh_table = ParamsTable(parent, "DH PARAMETERS", THEME["cyan"])
        self.dh_table.pack(fill="x", pady=(0, 8))
        self.rsa_table = ParamsTable(parent, "RSA PARAMETERS", THEME["violet"])
        self.rsa_table.pack(fill="x")

    # ── SIMULATION ───────────────────────────────────────────

    def _run(self):
        self._clear()
        self.statusbar.set_status("PROCESSING…", THEME["warning"])
        self.root.update()
        try:
            dh = DHParameters(
                p=int(self.dh_entries["p_dh"].get()),
                g=int(self.dh_entries["g_dh"].get()),
                a=int(self.dh_entries["a_dh"].get()),
                b=int(self.dh_entries["b_dh"].get()),
            )
            rsa = RSAParameters(
                p=int(self.rsa_entries["p_rsa"].get()),
                q=int(self.rsa_entries["q_rsa"].get()),
                e=int(self.rsa_entries["e_rsa"].get()),
            )
            msg_raw = self.msg_entry.get().strip()
            override_msg = int(msg_raw) if msg_raw.isdigit() else None
        except ValueError:
            self._err("Invalid input — integers required in all fields.")
            return

        ok, msg = self.engine.validate_dh(dh)
        if not ok:
            self._err(f"DH validation failed: {msg}")
            return
        ok, msg = self.engine.validate_rsa(rsa)
        if not ok:
            self._err(f"RSA validation failed: {msg}")
            return

        threading.Thread(target=self._simulate, args=(dh, rsa, override_msg),
                         daemon=True).start()

    def _simulate(self, dh, rsa, override_msg):
        delay = [0.0]
        L = self.log

        def log(txt, tag="", gap=0.04):
            L.write(txt, tag, delay[0])
            delay[0] += gap

        def sched(ms, fn):
            self.root.after(int(delay[0]*1000) + ms, fn)

        # ── DH ──────────────────────────────────────────────
        log("\n  ╔═══════════════════════════════════════════╗\n", "section", 0.01)
        log("  ║    PHASE 1 — DIFFIE-HELLMAN EXCHANGE      ║\n", "section", 0.01)
        log("  ╚═══════════════════════════════════════════╝\n\n", "section", 0.08)

        log("  ► STEP 1  Announce public parameters\n", "step", 0.05)
        log(f"    p (prime modulus)  = ", gap=0.01)
        log(f"{dh.p}\n", "value", 0.03)
        log(f"    g (generator)      = ", gap=0.01)
        log(f"{dh.g}\n", "value", 0.06)

        log("\n  ► STEP 2  Each party computes their public key\n", "step", 0.05)
        dh = self.engine.compute_dh(dh)
        log(f"    Alice:  A = g^a mod p\n", "formula", 0.03)
        log(f"            A = {dh.g}^{dh.a} mod {dh.p} = ", gap=0.01)
        log(f"{dh.A}\n", "value", 0.04)
        log(f"    Bob:    B = g^b mod p\n", "formula", 0.03)
        log(f"            B = {dh.g}^{dh.b} mod {dh.p} = ", gap=0.01)
        log(f"{dh.B}\n", "value", 0.07)

        log("\n  ► STEP 3  Exchange public keys over open channel\n", "step", 0.06)
        sched(0, lambda: self.flow.animate_dh())

        log("\n  ► STEP 4  Independently compute shared secret\n", "step", 0.06)
        log(f"    Alice:  K = B^a mod p = {dh.B}^{dh.a} mod {dh.p} = ", "formula", 0.01)
        log(f"{dh.shared_key}\n", "value", 0.04)
        log(f"    Bob:    K = A^b mod p = {dh.A}^{dh.b} mod {dh.p} = ", "formula", 0.01)
        log(f"{dh.shared_key}\n", "value", 0.04)
        log(f"\n    ✔  SHARED KEY ESTABLISHED — K = {dh.shared_key}\n", "success", 0.12)

        # Fill DH table
        dh_rows = [
            ("p  (prime)",       dh.p),
            ("g  (generator)",   dh.g),
            ("a  (Alice secret)",dh.a),
            ("b  (Bob secret)",  dh.b),
            ("A  (Alice public)",dh.A),
            ("B  (Bob public)",  dh.B),
            ("K  (shared key)",  dh.shared_key),
        ]
        for i,(k,v) in enumerate(dh_rows):
            d = delay[0] + i*0.06
            self.root.after(int(d*1000), lambda k=k, v=v: self.dh_table.add_row(k,v))
        delay[0] += 0.6

        # DH card
        dk = dh.shared_key
        self.root.after(int(delay[0]*1000),
            lambda: self.cards["DH Shared Key"].set_value(dk, f"K = {dk}"))
        delay[0] += 0.4

        # ── RSA ─────────────────────────────────────────────
        log("\n\n  ╔═══════════════════════════════════════════╗\n", "section", 0.01)
        log("  ║    PHASE 2 — RSA ENCRYPTION / DECRYPTION ║\n", "section", 0.01)
        log("  ╚═══════════════════════════════════════════╝\n\n", "section", 0.08)

        ok, msg = self.engine.compute_rsa(rsa)
        if not ok:
            log(f"\n  ✘ RSA Error: {msg}\n", "error")
            self.root.after(int(delay[0]*1000),
                lambda: self.statusbar.set_status("ERROR", THEME["error"]))
            return

        log("  ► STEP 1  Key generation\n", "step", 0.05)
        log(f"    n = p × q  =  {rsa.p} × {rsa.q}  =  ", "formula", 0.01)
        log(f"{rsa.n}\n", "value", 0.04)
        log(f"    φ(n) = (p-1)(q-1)  =  {rsa.p-1} × {rsa.q-1}  =  ", "formula", 0.01)
        log(f"{rsa.phi}\n", "value", 0.04)
        log(f"    gcd(e={rsa.e}, φ={rsa.phi})  =  ", "formula", 0.01)
        log(f"{math.gcd(rsa.e, rsa.phi)}  ", "value", 0.01)
        log(f"✔\n", "success", 0.04)
        log(f"    d = e⁻¹ mod φ(n)  =  ", "formula", 0.01)
        log(f"{rsa.d}\n", "value", 0.08)

        log("\n  ► STEP 2  Encrypt the DH shared key\n", "step", 0.06)
        plaintext = override_msg if override_msg is not None else dh.shared_key
        cipher    = self.engine.encrypt(plaintext, rsa.e, rsa.n)
        log(f"    Plaintext  M = {plaintext}\n", gap=0.04)
        log(f"    C = M^e mod n\n", "formula", 0.02)
        log(f"    C = {plaintext}^{rsa.e} mod {rsa.n}  =  ", "formula", 0.01)
        log(f"{cipher}\n", "value", 0.08)

        sched(0, lambda: self.flow.animate_rsa())

        log("\n  ► STEP 3  Decrypt to verify integrity\n", "step", 0.06)
        decrypted = self.engine.decrypt(cipher, rsa.d, rsa.n)
        log(f"    M' = C^d mod n\n", "formula", 0.02)
        log(f"    M' = {cipher}^{rsa.d} mod {rsa.n}  =  ", "formula", 0.01)
        log(f"{decrypted}\n", "value", 0.06)

        match = decrypted == plaintext
        if match:
            log(f"\n  ✔  M' == M  →  DECRYPTION SUCCESSFUL\n", "success", 0.10)
        else:
            log(f"\n  ✘  M' ≠  M  →  DECRYPTION FAILED\n", "error", 0.10)

        # RSA table
        rsa_rows = [
            ("p",           rsa.p),
            ("q",           rsa.q),
            ("n = p·q",     rsa.n),
            ("φ(n)",        rsa.phi),
            ("e  (public)",  rsa.e),
            ("d  (private)", rsa.d),
        ]
        for i,(k,v) in enumerate(rsa_rows):
            d = delay[0] + i*0.06
            self.root.after(int(d*1000), lambda k=k, v=v: self.rsa_table.add_row(k,v))
        delay[0] += 0.6

        cv, dv = cipher, decrypted
        self.root.after(int(delay[0]*1000),
            lambda: self.cards["RSA Ciphertext C"].set_value(cv, f"C = {cv}"))
        self.root.after(int(delay[0]*1000)+500,
            lambda: self.cards["RSA Decrypted M"].set_value(dv, f"M' = {dv}"))
        self.root.after(int(delay[0]*1000)+1000,
            lambda: self.statusbar.set_status(
                "COMPLETE — ALL PHASES SUCCESSFUL" if match else "COMPLETE — DECRYPTION MISMATCH",
                THEME["success"] if match else THEME["warning"]))

    def _clear(self):
        self.log.clear()
        self.dh_table.clear()
        self.rsa_table.clear()
        for c in self.cards.values(): c.reset()
        self.flow._draw_base()

    def _reset(self):
        self._clear()
        self.statusbar.set_status("READY", THEME["success"])

    def _randomize(self):
        """Generate random valid small primes for demo"""
        small_primes = [11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]
        p = random.choice([61, 71, 79, 83, 89, 97])
        g = random.randint(2, min(p-1, 15))
        a = random.randint(2, 30)
        b = random.randint(2, 30)
        rp = random.choice(small_primes)
        rq = random.choice([x for x in small_primes if x != rp])
        phi = (rp-1)*(rq-1)
        valid_e = [e for e in [3,5,7,11,13,17] if math.gcd(e,phi)==1]
        re = valid_e[0] if valid_e else 7

        for key, val in [("p_dh",str(p)),("g_dh",str(g)),
                          ("a_dh",str(a)),("b_dh",str(b))]:
            self.dh_entries[key].entry.delete(0,"end")
            self.dh_entries[key].entry.insert(0, val)
        for key, val in [("p_rsa",str(rp)),("q_rsa",str(rq)),("e_rsa",str(re))]:
            self.rsa_entries[key].entry.delete(0,"end")
            self.rsa_entries[key].entry.insert(0, val)

    def _err(self, msg):
        self.statusbar.set_status("ERROR", THEME["error"])
        self.log.write(f"\n  ✘  {msg}\n\n", "error")
        messagebox.showerror("Validation Error", msg)

# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    root = tk.Tk()
    app  = SecureKeyExchangePro(root)

    def on_close():
        app.bg.stop()
        app.flow.stop()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()