# -*- coding: utf-8 -*-
"""
gui_chatbot.py
Interfaz gráfica (Tkinter) para interactuar con el servidor de sockets del Chatbot V2.

Uso:
  1) Ejecuta primero el servidor:  python3 servidor_chatbot_v2.py
  2) Luego ejecuta esta GUI:       python3 gui_chatbot.py
"""
import socket
import threading
import queue
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 65432

class ChatGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("ChatBot V2 - Cliente GUI")
        self.geometry("900x560")
        self.minsize(820, 520)
        self.configure(bg="#f7f8fb")

        # Estado socket
        self.sock = None
        self.recv_thread = None
        self.recv_queue = queue.Queue()
        self.connected = False

        self._build_ui()
        self._poll_queue()

    # ---------- UI ----------
    def _build_ui(self):
        # Header
        self.header = tk.Frame(self, bg="#59b2ff", height=56)
        self.header.pack(side="top", fill="x")
        self.header.pack_propagate(False)

        self.title_lbl = tk.Label(self.header, text="MS. SMITH", fg="white", bg="#59b2ff",
                                  font=("Helvetica", 14, "bold"))
        self.title_lbl.pack(side="left", padx=16)

        self.host_var = tk.StringVar(value=DEFAULT_HOST)
        self.port_var = tk.StringVar(value=str(DEFAULT_PORT))
        ttk.Label(self.header, text="Host:", background="#59b2ff", foreground="white").pack(side="left")
        self.host_entry = ttk.Entry(self.header, textvariable=self.host_var, width=14)
        self.host_entry.pack(side="left", padx=(4, 10))
        ttk.Label(self.header, text="Puerto:", background="#59b2ff", foreground="white").pack(side="left")
        self.port_entry = ttk.Entry(self.header, textvariable=self.port_var, width=7)
        self.port_entry.pack(side="left", padx=(4, 10))

        self.connect_btn = ttk.Button(self.header, text="Conectar", command=self.toggle_connection)
        self.connect_btn.pack(side="right", padx=12, pady=8)

        # Cuerpo principal
        self.body = tk.Frame(self, bg="#f7f8fb")
        self.body.pack(side="top", fill="both", expand=True, padx=12, pady=(12, 8))

        # Izquierda: avatar simple
        self.left = tk.Frame(self.body, bg="#f7f8fb")
        self.left.pack(side="left", fill="y", padx=(0, 10))
        self.avatar_canvas = tk.Canvas(self.left, width=280, height=280, bg="#3da0ff", highlightthickness=0)
        self.avatar_canvas.pack(pady=16)
        self._draw_avatar(self.avatar_canvas)

        # Derecha: chat
        self.right = tk.Frame(self.body, bg="#f7f8fb")
        self.right.pack(side="left", fill="both", expand=True)

        self.chat_frame = tk.Frame(self.right, bg="#f7f8fb", bd=1, relief="solid")
        self.chat_frame.pack(side="top", fill="both", expand=True)

        self.text = tk.Text(self.chat_frame, wrap="word", state="disabled", bd=0, padx=10, pady=10)
        self.text.pack(side="left", fill="both", expand=True)
        self.scroll = ttk.Scrollbar(self.chat_frame, command=self.text.yview)
        self.scroll.pack(side="right", fill="y")
        self.text.configure(yscrollcommand=self.scroll.set)

        self.text.tag_configure("you", lmargin1=8, lmargin2=8, rmargin=80, spacing3=6, foreground="#111")
        self.text.tag_configure("bot", lmargin1=80, lmargin2=80, rmargin=8, spacing3=6, foreground="#0b4a6b")
        self.text.tag_configure("timestamp", foreground="#999", font=("Helvetica", 8))

        # Input inferior
        self.bottom = tk.Frame(self, bg="#f7f8fb")
        self.bottom.pack(side="bottom", fill="x", padx=12, pady=(0, 12))

        self.entry_var = tk.StringVar()
        self.entry = ttk.Entry(self.bottom, textvariable=self.entry_var)
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=6)
        self.entry.bind("<Return>", self._on_send)

        self.send_btn = ttk.Button(self.bottom, text="Enviar ▶", command=self._on_send)
        self.send_btn.pack(side="right")

    def _draw_avatar(self, c: tk.Canvas):
        w, h = int(c["width"]), int(c["height"])
        cx, cy = w//2, h//2
        c.create_oval(10, 10, w-10, h-10, outline="white", width=6)
        c.create_oval(cx-60, cy-40, cx+60, cy+80, fill="#8fd2ff", outline="")
        c.create_oval(cx-30, cy, cx-10, cy+20, fill="white", outline="")
        c.create_oval(cx+10, cy, cx+30, cy+20, fill="white", outline="")
        c.create_oval(cx-25, cy+5, cx-15, cy+15, fill="#3da0ff", outline="")
        c.create_oval(cx+15, cy+5, cx+25, cy+15, fill="#3da0ff", outline="")
        c.create_arc(cx-30, cy+20, cx+30, cy+60, start=200, extent=140, style="arc", width=4, outline="white")
        c.create_arc(cx-80, cy-10, cx+80, cy+120, start=200, extent=140, style="arc", width=10, outline="white")

    # ---------- Conexión ----------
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
            self.connect_btn.configure(text="Desconectar")
            self._append_bot("Conectado. Escribe tu pregunta u operación. Ej.: '¿Cuánto es 2 más dos?'.")
            self.recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
            self.recv_thread.start()
        except Exception as e:
            self.sock = None
            self.connected = False
            messagebox.showerror("No se pudo conectar", f"{e}")

    def _disconnect(self):
        try:
            if self.sock:
                try:
                    self.sock.sendall("salir\n".encode("utf-8"))
                except Exception:
                    pass
                self.sock.close()
        finally:
            self.sock = None
            self.connected = False
            self.connect_btn.configure(text="Conectar")
            self._append_bot("Desconectado.")

    def _recv_loop(self):
        try:
            while self.connected and self.sock:
                data = self.sock.recv(4096)
                if not data:
                    break
                msg = data.decode("utf-8", errors="ignore").strip()
                if msg:
                    self.recv_queue.put(msg)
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

    # ---------- Mensajería ----------
    def _on_send(self, event=None):
        text = self.entry_var.get().strip()
        if not text:
            return
        self.entry_var.set("")
        self._append_you(text)
        if not self.connected or not self.sock:
            self._append_bot("No estás conectado. Presiona 'Conectar'.")
            return
        try:
            self.sock.sendall((text + "\n").encode("utf-8"))
        except Exception as e:
            self._append_bot(f"Error enviando: {e}")
            self._disconnect()

    def _append_you(self, msg):
        self.text.configure(state="normal")
        self.text.insert("end", f"Tú  ({self._ts()}):\n", ("timestamp",))
        self.text.insert("end", msg + "\n\n", ("you",))
        self.text.configure(state="disabled")
        self.text.see("end")

    def _append_bot(self, msg):
        self.text.configure(state="normal")
        self.text.insert("end", f"Bot ({self._ts()}):\n", ("timestamp",))
        self.text.insert("end", msg + "\n\n", ("bot",))
        self.text.configure(state="disabled")
        self.text.see("end")

    def _ts(self):
        return datetime.now().strftime("%H:%M:%S")

if __name__ == "__main__":
    app = ChatGUI()
    app.mainloop()
