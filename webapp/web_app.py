# -*- coding: utf-8 -*-
"""
web_app.py
Sirve una página HTML/CSS/JS y reenvía mensajes al servidor del bot por sockets.
Uso:
  1) Terminal 1: python3 servidor_chatbot_v2.py
  2) Terminal 2: python3 -m pip install flask && python3 web_app.py
  3) Navegador:  http://127.0.0.1:5000
"""
import socket, threading
from flask import Flask, request, jsonify, Response

BOT_HOST = "127.0.0.1"
BOT_PORT = 65432

app = Flask(__name__)

# Conexión persistente al bot
_bot_sock = None
_sock_lock = threading.Lock()
_welcome_cache = ""

def connect_bot():
    global _bot_sock, _welcome_cache
    if _bot_sock:
        return True, _welcome_cache
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((BOT_HOST, BOT_PORT))
        s.settimeout(1.0)
        try:
            welcome = s.recv(4096).decode("utf-8", errors="ignore").strip()
        except Exception:
            welcome = ""
        s.settimeout(None)
        _bot_sock = s
        _welcome_cache = welcome
        return True, welcome
    except Exception as e:
        _bot_sock = None
        return False, str(e)

def ask_bot(message: str) -> str:
    global _bot_sock
    ok, _ = connect_bot()
    if not ok or not _bot_sock:
        return "No puedo conectar con el servidor del bot. ¿Está corriendo?"
    with _sock_lock:
        try:
            _bot_sock.sendall((message + "\n").encode("utf-8"))
            data = _bot_sock.recv(4096)
            if not data:
                return "Conexión cerrada por el servidor."
            return data.decode("utf-8", errors="ignore").strip()
        except Exception as e:
            _bot_sock = None
            return f"Error de comunicación: {e}"

@app.route("/")
def index():
    return Response(INDEX_HTML, mimetype="text/html; charset=utf-8")

@app.post("/connect")
def http_connect():
    ok, welcome = connect_bot()
    if ok:
        return jsonify({"ok": True, "welcome": welcome})
    return jsonify({"ok": False, "error": welcome}), 500

@app.post("/ask")
def http_ask():
    data = request.get_json(force=True, silent=True) or {}
    msg = (data.get("message") or "").strip()
    if not msg:
        return jsonify({"ok": False, "error": "Mensaje vacío."}), 400
    reply = ask_bot(msg)
    return jsonify({"ok": True, "reply": reply})

# -------- HTML + CSS + JS (UI tipo tus imágenes) --------
INDEX_HTML = r"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>ChatBot V2 (Web)</title>
<style>
  :root{--grad-a:#7dd3fc;--grad-b:#60a5fa;--bg:#f7f8fb;--bot:#0b4a6b;--card:#fff}
  *{box-sizing:border-box} body{margin:0;background:var(--bg);font:16px/1.4 system-ui,-apple-system,Segoe UI,Roboto}
  .shell{max-width:1100px;margin:24px auto;padding:0 16px}
  .top{height:56px;background:linear-gradient(90deg,var(--grad-a),var(--grad-b));border-radius:10px;color:#fff;display:flex;align-items:center;gap:12px;padding:0 16px}
  .title{font-weight:700;letter-spacing:.5px;margin-right:auto}
  .inline{display:flex;align-items:center;gap:6px}
  .inline input{width:130px;padding:6px 8px;border:none;border-radius:8px}
  .btn{border:none;border-radius:10px;padding:8px 12px;background:#fff;color:#0b3b7a;cursor:pointer;font-weight:600}
  .grid{display:grid;grid-template-columns:340px 1fr;gap:16px;margin-top:16px}
  .panel{background:var(--card);border:2px solid #4753ff22;border-radius:14px;padding:14px}
  .avatar{display:grid;place-items:center;height:100%}
  .botcircle{width:260px;height:260px;background:linear-gradient(160deg,var(--grad-a),var(--grad-b));border-radius:20px;display:grid;place-items:center}
  .svg{width:200px;height:200px}
  .chat{display:flex;flex-direction:column;height:520px}
  .log{flex:1;overflow:auto;padding-right:6px}
  .bubble{max-width:78%;padding:10px 12px;border-radius:14px;margin:8px 0;box-shadow:0 1px 0 rgba(0,0,0,.05)}
  .me{background:#eef5ff;border:1px solid #b7c6ff;margin-left:auto}
  .bot{background:#e6f7ff;border:1px solid #b3e0ff;color:var(--bot)}
  .stamp{font-size:12px;color:#8089a0;margin:0 4px}
  .inputrow{display:flex;gap:8px;margin-top:8px}
  .inputrow input{flex:1;padding:10px 12px;border:1px solid #cfd7ff;border-radius:12px}
  .send{min-width:110px}
  @media (max-width:980px){.grid{grid-template-columns:1fr}.chat{height:520px}}
</style>
</head>
<body>
  <div class="shell">
    <div class="top">
      <div class="title">MS. SMITH</div>
      <div class="inline"><label>Host</label><input id="host" value="127.0.0.1"><label>Puerto</label><input id="port" value="65432"></div>
      <button id="connect" class="btn">Conectar</button>
    </div>
    <div class="grid">
      <div class="panel avatar">
        <div class="botcircle">
          <svg class="svg" viewBox="0 0 256 256" fill="none">
            <circle cx="128" cy="128" r="110" stroke="white" stroke-width="10"/>
            <circle cx="128" cy="140" r="70" fill="#8fd2ff"/>
            <circle cx="100" cy="140" r="16" fill="white"/><circle cx="156" cy="140" r="16" fill="white"/>
            <circle cx="100" cy="140" r="8" fill="#3da0ff"/><circle cx="156" cy="140" r="8" fill="#3da0ff"/>
            <path d="M95 165 Q128 185 161 165" stroke="white" stroke-width="6" fill="none"/>
            <path d="M60 150 Q128 80 196 150" stroke="white" stroke-width="12" fill="none"/>
          </svg>
        </div>
      </div>
      <div class="panel chat">
        <div id="log" class="log"></div>
        <div class="inputrow">
          <input id="message" placeholder="Escribe tu pregunta... Ej.: ¿Cuánto es 2 más dos?">
          <button id="send" class="btn send">Enviar ▶</button>
        </div>
      </div>
    </div>
  </div>
<script>
const $ = s=>document.querySelector(s), log=$("#log"), btnConnect=$("#connect"), btnSend=$("#send"), msg=$("#message");
function addBubble(text, who){const b=document.createElement("div");b.className="bubble "+(who==="me"?"me":"bot");const p=document.createElement("div");p.textContent=text;const ts=document.createElement("div");ts.className="stamp";ts.textContent=new Date().toLocaleTimeString();b.appendChild(p);b.appendChild(ts);log.appendChild(b);log.scrollTop=log.scrollHeight;}
async function connect(){btnConnect.disabled=true;try{const r=await fetch("/connect",{method:"POST"});const d=await r.json();if(d.ok){addBubble(d.welcome||"Conectado al bot. ¡Listo!", "bot");btnConnect.textContent="Conectado";}else{addBubble("No se pudo conectar: "+(d.error||"desconocido"),"bot");}}catch(e){addBubble("Error: "+e,"bot");}finally{btnConnect.disabled=false;}}
async function send(){const text=msg.value.trim();if(!text)return;addBubble(text,"me");msg.value="";try{const r=await fetch("/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:text})});const d=await r.json();if(d.ok){addBubble(d.reply,"bot");}else{addBubble("Error: "+(d.error||"desconocido"),"bot");}}catch(e){addBubble("Error de red: "+e,"bot");}}
btnConnect.addEventListener("click", connect); btnSend.addEventListener("click", send); msg.addEventListener("keydown", e=>{if(e.key==="Enter"){e.preventDefault();send();}});
</script>
</body></html>
"""
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
