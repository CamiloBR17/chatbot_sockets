# -*- coding: utf-8 -*-
import json, random, socket, threading, unicodedata
from pathlib import Path

HOST, PORT, ENC = "127.0.0.1", 65432, "utf-8"
BASE = (Path(__file__).resolve().parent / "base_conocimiento.json")

def _normalize(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn").strip()

def load_kb():
    if BASE.exists():
        with BASE.open("r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "intenciones":[
            {"nombre":"saludo","patrones":["hola","buenos dias","buenas tardes","buenas noches"],
             "respuestas":["¡Hola! Soy MS.SMITH 🤖. ¿En qué te ayudo?"]},
            {"nombre":"juego_tres_rayas","patrones":["tres rayas","tres en raya","tic tac toe","jugar tres rayas"],
             "respuestas":["🎮 Escribe 'jugar tres rayas' en la interfaz web para abrir el juego."]}
        ],
        "respuestas_genericas":["Interesante 🤔, cuéntame más."]
    }

KB = load_kb()

def reply(text: str) -> str:
    t = _normalize(text)
    for intent in KB.get("intenciones", []):
        for p in intent.get("patrones", []):
            if _normalize(p) in t:
                lst = intent.get("respuestas", [])
                if lst: return random.choice(lst)
    gen = KB.get("respuestas_genericas", [])
    return random.choice(gen) if gen else "No entendí, ¿podrías reformular?"

def handle(conn: socket.socket, addr):
    ip, port = addr
    print(f"[+] {ip}:{port}")
    with conn:
        buf = b""
        while True:
            chunk = conn.recv(4096)
            if not chunk: break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                msg = line.decode(ENC, errors="ignore").strip()
                if not msg: continue
                if _normalize(msg) in ("salir","exit","quit"):
                    conn.sendall("Hasta luego 👋\n".encode(ENC)); return
                conn.sendall((reply(msg)+"\n").encode(ENC))
    print(f"[-] {ip}:{port}")

def serve():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, PORT)); s.listen()
        print(f"🤖 Servidor listo en {HOST}:{PORT}")
        while True:
            conn, addr = s.accept()
            threading.Thread(target=handle, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    serve()
