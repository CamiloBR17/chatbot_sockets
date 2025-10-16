from flask import Flask, render_template, request, jsonify
import socket, unicodedata

app = Flask(__name__)

HOST = "127.0.0.1"
PORT = 65432

def _normalize(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")

TRIGGERS_TTT = ["tres rayas","tres en raya","tic tac toe","jugar tres rayas","jugar tres en raya"]
TRIGGERS_CHESS = ["ajedrez","chess","jugar ajedrez","juguemos ajedrez","jugar ajeddrez","juguemos ajeddrez"]

def ask_backend(text):
    try:
        with socket.create_connection((HOST, PORT), timeout=3.0) as s:
            s.sendall((text + "\n").encode("utf-8"))
            chunks = []
            s.settimeout(2.0)
            while True:
                try:
                    data = s.recv(4096)
                    if not data: break
                    chunks.append(data.decode("utf-8", errors="ignore"))
                    if "\n" in chunks[-1]: break
                except socket.timeout:
                    break
            msg = "".join(chunks).strip()
            return msg or "(sin respuesta)"
    except Exception as e:
        return f"[El backend no responde: {e}]"

@app.route("/")
def home():
    return render_template("chat.html")

@app.route("/api/send", methods=["POST"])
def api_send():
    text = (request.json or {}).get("msg","").strip()
    if not text:
        return jsonify({"reply":"(mensaje vacío)"})
    norm = _normalize(text)
    if any(p in norm for p in TRIGGERS_TTT):
        return jsonify({"reply":"🎮 Abriendo Tres Rayas…","action":"open_ttt"})
    if any(p in norm for p in TRIGGERS_CHESS):
        return jsonify({"reply":"♟️ Abriendo Ajedrez…","action":"open_chess"})
    return jsonify({"reply": ask_backend(text)})

@app.route("/tres_rayas")
def tres_rayas():
    return render_template("tres_rayas.html")

@app.route("/ajedrez")
def ajedrez():
    return render_template("ajedrez.html")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
