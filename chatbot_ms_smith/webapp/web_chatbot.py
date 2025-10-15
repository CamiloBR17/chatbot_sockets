from flask import Flask, render_template, request, jsonify
import socket, unicodedata

app = Flask(__name__)

def _normalize(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")

TRIGGERS_TTT = ["tres rayas","tres en raya","tic tac toe","jugar tres rayas","jugar tres en raya"]

def ask_socket(text, host="127.0.0.1", port=65432, timeout=3.0):
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.sendall((text+"\n").encode("utf-8"))
            data = s.recv(4096).decode("utf-8", errors="ignore").strip()
            return data or "(sin respuesta)"
    except Exception as e:
        return f"[Error con el servidor de sockets: {e}]"

@app.route("/")
def home():
    return render_template("chat.html")

@app.route("/tres_rayas")
def tres_rayas():
    return render_template("tres_rayas.html")

@app.route("/api/send", methods=["POST"])
def api_send():
    text = (request.json or {}).get("message","").strip()
    if not text:
        return jsonify({"reply":"No recibí texto 🤔"})
    if any(p in _normalize(text) for p in TRIGGERS_TTT):
        return jsonify({"reply":"🎮 Abriendo el juego de Tres Rayas…","action":"open_ttt"})
    return jsonify({"reply": ask_socket(text)})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
