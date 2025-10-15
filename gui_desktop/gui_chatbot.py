# -*- coding: utf-8 -*-
"""
GUI moderna tipo Copilot/ChatGPT
- ttkbootstrap (tema darkly)
- Burbujas legibles con buen contraste
- Avatar GIF animado (assets/avatar.gif)
- Barra superior estilo Copilot
- Intención "tres rayas" -> abre tres_rayas/index.html
"""
import socket, threading, queue, pathlib, unicodedata, webbrowser
import tkinter as tk
from datetime import datetime
from PIL import Image, ImageTk, ImageSequence
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import messagebox

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 65432

# ---------- PALETA (alto contraste) ----------
UI_BG   = "#0b0f19"   # fondo general
CARD_BG = "#0e1626"   # paneles
CHAT_BG = "#0c1222"   # área de chat

ME_BG   = "#1f2937"   # burbuja usuario
BOT_BG  = "#111827"   # burbuja bot
ME_FG   = "#f0f6ff"
BOT_FG  = "#cfe6ff"

# ---------- INTENCIÓN: "TRES RAYAS" ----------
TRIGGERS = [
    "vamos a jugar juego de tres rayas",
    "jugar tres rayas",
    "jugar tres en raya",
    "tic tac toe",
]
def _normalize(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")
def _matches_tres_rayas(text: str) -> bool:
    t = _normalize(text)
    return any(p in t for p in TRIGGERS)
def _open_tres_rayas() -> bool:
    path = pathlib.Path(__file__).resolve().parent / "tres_rayas" / "index.html"
    if path.exists():
        webbrowser.open(path.as_uri()); return True
    return False


class ChatGUI(tb.Window):
    def __init__(self):
        super().__init__(themename="darkly")
        self.title("MS. SMITH — ChatBot Copilot Edition")
        self.geometry("1100x720")
        self.minsize(960, 620)
        self.configure(bg=UI_BG)

        # Estado socket
        self.sock = None
        self.recv_thread = None
        self.recv_queue = queue.Queue()
        self.connected = False

        self._build_ui()
        self._start_avatar_gif()
        self._poll_queue()

    # ---------- INTERFAZ ----------
    def _build_ui(self):
        # HEADER tipo Copilot
        header = tb.Frame(self, bootstyle=SECONDARY, padding=10)
        header.pack(side="top", fill="x")
        tb.Label(header, text="🤖  MS. SMITH",
                 font=("Segoe UI", 18, "bold")).pack(side="left", padx=(8, 20))

        self.host_var = tk.StringVar(value=DEFAULT_HOST)
        self.port_var = tk.StringVar(value=str(DEFAULT_PORT))
        tb.Label(header, text="Host:", bootstyle=INFO).pack(side="left")
        tb.Entry(header, textvariable=self.host_var, width=16).pack(side="left", padx=(4, 10))
        tb.Label(header, text="Puerto:", bootstyle=INFO).pack(side="left")
        tb.Entry(header, textvariable=self.port_var, width=8).pack(side="left", padx=(4, 10))
        self.connect_btn = tb.Button(header, text="Conectar", width=12,
                                     bootstyle=PRIMARY, command=self.toggle_connection)
        self.connect_btn.pack(side="right")

        # Separador sutil
        tk.Frame(self, bg="#1e2a46", height=1).pack(fill="x")

        # BODY
        body = tb.Frame(self, padding=12)
        body.pack(fill="both", expand=True)

        # Panel izquierdo (Avatar)
        left = tb.Frame(body)
        left.pack(side="left", fill="y", padx=(0, 14))
        self.avatar_label = tb.Label(left)
        self.avatar_label.pack(pady=(12, 12))
        tb.Label(left, text="Asistente virtual activo 💡", bootstyle=INFO).pack()

        # Panel derecho (Chat)
        right = tb.Frame(body)
        right.pack(side="left", fill="both", expand=True)

        # Chat con scroll (canvas + frame interno con bg controlado)
        self.chat_canvas = tk.Canvas(right, highlightthickness=0, bg=CHAT_BG)
        self.chat_canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar = tb.Scrollbar(right, orient="vertical", command=self.chat_canvas.yview)
        self.scrollbar.pack(side="right", fill="y")

        self.chat_inner = tk.Frame(self.chat_canvas, bg=CHAT_BG)  # tk.Frame para permitir bg
        self.chat_inner.bind("<Configure>",
            lambda e: self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all")))
        self.chat_window = self.chat_canvas.create_window((0, 0), window=self.chat_inner, anchor="nw")
        self.chat_canvas.configure(yscrollcommand=self.scrollbar.set)
        self.chat_canvas.bind("<Configure>", self._resize_chat_width)

        # Input
        bottom = tb.Frame(self, padding=10)
        bottom.pack(side="bottom", fill="x")
        self.entry_var = tk.StringVar()
        self.entry = tb.Entry(bottom, textvariable=self.entry_var)
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=6)
        self.entry.bind("<Return>", self._on_send)
        tb.Button(bottom, text="Enviar ▶", bootstyle=SUCCESS, command=self._on_send).pack(side="right")

        # Colores de burbujas
        self.me_bg  = ME_BG
        self.bot_bg = BOT_BG
        self.me_fg  = ME_FG
        self.bot_fg = BOT_FG

    def _resize_chat_width(self, event):
        # Mantiene el ancho del contenedor igual al canvas
        self.chat_canvas.itemconfigure(self.chat_window, width=event.width)
        # Ajusta wrap de los labels cuando cambie el ancho
        wrap = max(480, event.width - 220)
        for row in self.chat_inner.winfo_children():
            try:
                shadow = row.winfo_children()[1]
                bubble = shadow.winfo_children()[0]
                for w in bubble.winfo_children():
                    if isinstance(w, tk.Label) and w.cget("font") != ("Segoe UI", 8):
                        w.configure(wraplength=wrap)
            except Exception:
                pass

    # ---------- AVATAR GIF ----------
    def _start_avatar_gif(self):
        gif_path = pathlib.Path(__file__).resolve().parent / "assets" / "avatar.gif"
        try:
            im = Image.open(gif_path)
        except Exception:
            self.avatar_label.configure(text="(Agrega assets\\avatar.gif)", bootstyle=DANGER)
            return
        self._frames = [
            ImageTk.PhotoImage(f.convert("RGBA").resize((220, 220), Image.LANCZOS))
            for f in ImageSequence.Iterator(im)
        ]
        self._delays = [max(60, im.info.get("duration", 100))] * len(self._frames)
        self._gif_idx = 0
        self._animate()

    def _animate(self):
        if not hasattr(self, "_frames"): return
        self.avatar_label.configure(image=self._frames[self._gif_idx])
        delay = self._delays[self._gif_idx]
        self._gif_idx = (self._gif_idx + 1) % len(self._frames)
        self.after(delay, self._animate)

    # ---------- CONEXIÓN ----------
    def toggle_connection(self):
        if self.connected:
            self._disconnect()
        else:
            host = self.host_var.get().strip() or DEFAULT_HOST
            try:
                port = int(self.port_var.get())
            except ValueError:
                messagebox.showerror("Puerto inválido", "El puerto debe ser un número entero.")
                return
            self._connect(host, port)

    def _connect(self, host, port):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((host, port))
            self.connected = True
            self.connect_btn.configure(text="Desconectar", bootstyle=DANGER)
            self._append_bot("Conectado ✅. Escribe un mensaje o di: *vamos a jugar juego de tres rayas*.")
            self.recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
            self.recv_thread.start()
        except Exception as e:
            messagebox.showerror("Error de conexión", str(e))

    def _disconnect(self):
        if self.sock:
            try:
                self.sock.sendall("salir\n".encode("utf-8"))
            except Exception:
                pass
            self.sock.close()
        self.sock = None
        self.connected = False
        self.connect_btn.configure(text="Conectar", bootstyle=PRIMARY)
        self._append_bot("Desconectado del servidor.")

    def _recv_loop(self):
        try:
            while self.connected and self.sock:
                data = self.sock.recv(4096)
                if not data: break
                msg = data.decode("utf-8", errors="ignore").strip()
                if msg: self.recv_queue.put(msg)
        except OSError:
            pass
        finally:
            if self.connected:
                self.recv_queue.put("[Conexión cerrada por el servidor]")
                self.connected = False

    def _poll_queue(self):
        try:
            while True:
                msg = self.recv_queue.get_nowait()
                self._append_bot(msg)
        except queue.Empty:
            pass
        self.after(80, self._poll_queue)

    # ---------- ENVÍO ----------
    def _on_send(self, event=None):
        text = self.entry_var.get().strip()
        if not text: return
        self.entry_var.set("")
        self._append_you(text)

        # Intención: abrir Tres Rayas
        if _matches_tres_rayas(text):
            if _open_tres_rayas():
                self._append_bot("🎮 Abriendo el juego de Tres Rayas…")
            else:
                self._append_bot("⚠️ No se encontró 'tres_rayas/index.html'.")
            return

        if not self.connected:
            self._append_bot("No estás conectado al servidor.")
            return
        try:
            self.sock.sendall((text + "\n").encode("utf-8"))
        except Exception as e:
            self._append_bot(f"Error al enviar: {e}")
            self._disconnect()

    # ---------- BURBUJAS ----------
    def _append_you(self, msg: str):
        self._append_bubble(msg, me=True)

    def _append_bot(self, msg: str):
        self._append_bubble(msg, me=False)

    def _append_bubble(self, msg: str, me: bool):
        # fila contenedora
        row = tb.Frame(self.chat_inner)
        row.pack(fill="x", padx=12, pady=6)

        side = "right" if me else "left"
        tb.Frame(row).pack(side="left" if me else "right", expand=True, fill="x")

        # sombra sutil
        shadow = tk.Frame(row, bg="#0a0f1a")
        shadow.pack(side=side, padx=3, pady=(3, 2))

        # burbuja
        bubble = tk.Frame(
            shadow,
            bg=(self.me_bg if me else self.bot_bg),
            padx=14, pady=10, bd=0, relief="flat",
            highlightthickness=1, highlightbackground="#1e2a46"
        )
        bubble.pack()

        # texto
        wrap = max(480, self.chat_canvas.winfo_width() - 220)
        lbl = tk.Label(
            bubble, text=msg, wraplength=wrap, justify="left",
            bg=(self.me_bg if me else self.bot_bg),
            fg=(self.me_fg if me else self.bot_fg),
            font=("Segoe UI", 11)
        )
        lbl.pack(anchor="w")

        # hora
        ts = tk.Label(
            bubble, text=datetime.now().strftime("%H:%M"),
            bg=(self.me_bg if me else self.bot_bg),
            fg="#9fb2c7", font=("Segoe UI", 8)
        )
        ts.pack(anchor="e", pady=(4, 0))

        # autoscroll
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)


if __name__ == "__main__":
    app = ChatGUI()
    app.mainloop()
