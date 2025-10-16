# -*- coding: utf-8 -*-
"""
MS.SMITH backend unificado:
 - Primero: operaciones en español (V2)
 - Luego: KB de 50 pares (V2)
 - Luego: intents JSON (ayuda/saludo/despedida)
 - Fallback: ELIZA (V3 mini)
 - Memoria por sesión (historial corto)
"""
import socket, threading, re, json, os, unicodedata

HOST = "127.0.0.1"
PORT = 65432

BASE_PATH = os.path.join(os.path.dirname(__file__), "base_conocimiento.json")

# ---------------- Normalización ----------------
def normalize(text: str) -> str:
    text = text.lower().strip()
    trans = str.maketrans("áéíóúüñ¿¡?", "aeiouun???")
    text = text.translate(trans)
    text = re.sub(r"[,.;:!¡¿?\(\)\[\]\{\}]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

def _normalize_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")

# ---------------- Intents JSON ----------------
def load_kb_json():
    try:
        with open(BASE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("intenciones", [])
    except Exception:
        return []
INTENTS_JSON = load_kb_json()

def rule_intents_json(text):
    n = _normalize_accents(text)
    for it in INTENTS_JSON:
        for p in it.get("patrones", []):
            if _normalize_accents(p) in n:
                rs = it.get("respuestas", [])
                if rs: return rs[0]
    return None

# ---------------- V2: números y operaciones ----------------
UNITS = {"cero":0,"uno":1,"una":1,"un":1,"dos":2,"tres":3,"cuatro":4,"cinco":5,"seis":6,"siete":7,"ocho":8,"nueve":9}
TEENS = {"diez":10,"once":11,"doce":12,"trece":13,"catorce":14,"quince":15,"dieciseis":16,"diecisiete":17,"dieciocho":18,"diecinueve":19}
TENS = {"veinte":20,"treinta":30,"cuarenta":40,"cincuenta":50,"sesenta":60,"setenta":70,"ochenta":80,"noventa":90}
SPECIAL_21_29 = {
    "veintiuno":21,"veintiun":21,"veinteyuno":21,"veintidos":22,"veintedos":22,
    "veintitres":23,"veinticuatro":24,"veinticinco":25,"veintiseis":26,
    "veintisiete":27,"veintiocho":28,"veintinueve":29
}
def words_to_int(words):
    if not words: return None
    joined = "".join(words)
    try:
        if "." in joined or "," in joined:
            joined = joined.replace(",", ".")
            return float(joined)
        return float(int(joined))
    except ValueError:
        pass
    if len(words) == 1:
        w = words[0]
        if w in SPECIAL_21_29: return float(SPECIAL_21_29[w])
        if w in UNITS: return float(UNITS[w])
        if w in TEENS: return float(TEENS[w])
        if w in TENS: return float(TENS[w])
        return None
    if len(words) == 3 and words[1] == "y":
        tens = words[0]; unit = words[2]
        if tens not in TENS: return None
        base = TENS[tens]
        try:
            u = float(int(unit))
        except ValueError:
            if unit in UNITS: u = float(UNITS[unit])
            else: return None
        return float(base + u)
    try:
        return float(int(words[0]))
    except ValueError:
        return None

OPS = {
    "+":"suma","mas":"suma","suma":"suma","sumado":"suma",
    "-":"resta","menos":"resta","resta":"resta",
    "*":"mult","x":"mult","por":"mult","multiplicado":"mult","veces":"mult",
    "/":"div","entre":"div","dividido":"div","division":"div","sobre":"div"
}
def compute_from_sides(left_str, right_str, sym):
    a = words_to_int(left_str.strip().split())
    b = words_to_int(right_str.strip().split())
    if a is None or b is None: return (False, None)
    if sym == "+": r = a + b
    elif sym == "-": r = a - b
    elif sym in ("*","x"): r = a * b
    elif sym == "/":
        if b == 0: return (True, "No puedo dividir entre cero.")
        r = a / b
    else: return (False, None)
    r_txt = str(int(r)) if abs(r - int(r)) < 1e-9 else f"{r:.6f}".rstrip("0").rstrip(".")
    return (True, f"El resultado es {r_txt}.")
def try_parse_math(q_norm: str):
    q = q_norm
    for prefix in ("cuanto es","cuantos son","cual es","resultado de","resuelve"):
        if q.startswith(prefix):
            q = q[len(prefix):].strip()
    tokens = q.split()
    for t in tokens:
        for sym in ["+","-","*","x","/"]:
            if sym in t and t.count(sym) == 1 and len(t) > 1:
                left,right = t.split(sym)
                return compute_from_sides(left, right, sym)
    op_pos = None; op_kind = None
    for i, t in enumerate(tokens):
        if t in OPS:
            op_pos = i; op_kind = OPS[t]; break
    if op_pos is None:
        if "dividido entre" in q:
            sides = q.split("dividido entre")
            return compute_from_sides(sides[0], sides[1], "/")
        return (False, None)
    left = [t for t in tokens[:op_pos] if t not in ("que","es")]
    right = [t for t in tokens[op_pos+1:] if t not in ("que","es")]
    if tokens[op_pos] in ("dividido","division") and right and right[0] == "entre":
        right = right[1:]; op_kind = "div"
    a = words_to_int(left); b = words_to_int(right)
    if a is None or b is None: return (False, None)
    try:
        if   op_kind == "suma": r = a + b
        elif op_kind == "resta": r = a - b
        elif op_kind == "mult": r = a * b
        elif op_kind == "div":
            if b == 0: return (True, "No puedo dividir entre cero.")
            r = a / b
        else: return (False, None)
    except Exception as e:
        return (True, f"Ocurrió un error: {e}")
    r_txt = str(int(r)) if abs(r - int(r)) < 1e-9 else f"{r:.6f}".rstrip("0").rstrip(".")
    return (True, f"El resultado es {r_txt}.")

# ---------------- V2: KB 50 ----------------
KB = {
    # 1-10
    "como te llamas": "Mi nombre es Pedro.",
    "quien te creo": "Fui creado con Python para fines educativos.",
    "que eres": "Soy un chatbot que responde preguntas y resuelve operaciones básicas.",
    "en que lenguaje estas programado": "En Python, usando sockets.",
    "que puedes hacer": "Responder preguntas y hacer operaciones básicas.",
    "cuantos anos tienes": "No tengo edad; soy un programa.",
    "de donde eres": "Ejecuto en la computadora donde corre el servidor.",
    "cual es tu color favorito": "Azul.",
    "cual es tu comida favorita": "Los bytes.",
    "eres un robot": "Soy software, no un robot fisico.",
    # 11-20
    "que es un socket": "Punto de comunicación para enviar y recibir datos entre procesos en red.",
    "que puerto usas": "Uso el 65432 por defecto.",
    "que protocolo usas": "TCP.",
    "quien es tu mejor amigo": "El cliente que hace preguntas.",
    "como estas": "Funcionando, gracias por preguntar.",
    "que es python": "Un lenguaje de programacion sencillo y potente.",
    "que es un diccionario": "Estructura clave-valor en Python.",
    "cuantas preguntas sabes": "Tengo 50 respuestas en esta version.",
    "puedes aprender": "En esta version no aprendo; uso una base fija.",
    "que es tcp": "Protocolo confiable orientado a conexion.",
    # 21-30
    "que es udp": "Protocolo sin conexion y sin garantias de entrega.",
    "que es cliente": "Programa que inicia la comunicacion.",
    "que es servidor": "Programa que espera conexiones y responde.",
    "que es ip": "Protocolo que identifica equipos en red.",
    "que es localhost": "Nombre de la computadora local (127.0.0.1).",
    "que es codificacion utf8": "Esquema para representar texto en bytes.",
    "que hora es": "No tengo reloj en esta version.",
    "que dia es hoy": "No llevo fecha.",
    "que es una excepcion": "Error manejable con try-except.",
    "que es una lista": "Coleccion ordenada y mutable en Python.",
    # 31-40
    "que es una tupla": "Coleccion ordenada e inmutable.",
    "que es una cadena": "Texto en Python (str).",
    "que version eres": "Segunda version del chatbot (V2).",
    "cual es la capital de mexico": "Ciudad de Mexico.",
    "cual es la capital de jalisco": "Guadalajara.",
    "que es un puerto": "Numero que identifica un servicio dentro de un host.",
    "que es serializacion": "Convertir objetos a bytes.",
    "que es json": "Formato de intercambio de datos basado en texto.",
    "que es pep8": "Guia de estilo para Python.",
    "que es pep": "Propuesta de mejora de Python.",
    # 41-50
    "que es github": "Plataforma para repositorios git.",
    "que es git": "Sistema de control de versiones distribuido.",
    "que es una funcion": "Bloque reutilizable de codigo.",
    "que es una variable": "Nombre que referencia un valor.",
    "que es un bug": "Error o defecto en el software.",
    "que es depurar": "Proceso de encontrar y corregir bugs.",
    "que es ide": "Entorno de desarrollo integrado.",
    "que es una api": "Interfaz para comunicacion entre aplicaciones.",
    "que es una base de datos": "Sistema para almacenar informacion estructurada.",
    "adios": "Hasta luego. Escribe 'salir' para cerrar."
}
assert len(KB) == 50

# ---------------- ELIZA mini ----------------
REFLECT = {
    "yo":"tu","me":"te","mi":"tu","mio":"tuyo","mios":"tuyos","mia":"tuya","mias":"tuyas","mis":"tus",
    "tu":"mi","tuyo":"mio","tuyos":"mios","tuya":"mia","tuyas":"mias","tus":"mis",
    "soy":"eres","estoy":"estas","era":"eras","fui":"fuiste","sere":"seras",
    "conmigo":"contigo","contigo":"conmigo","nosotros":"ustedes","ustedes":"nosotros"
}
def reflect(fragment: str) -> str:
    tokens = fragment.strip().split()
    mapped = [REFLECT.get(t, t) for t in tokens]
    return " ".join(mapped)
ELIZA_RULES = [
    (r".*\b(necesito|necesito que)\s+(.*)",        ["¿Por qué necesitas {x}?"]),
    (r".*\b(quiero|quisiera)\s+(.*)",              ["¿Por qué quieres {x}?"]),
    (r".*\b(me siento|me siento muy)\s+(.*)",      ["¿Con qué frecuencia te sientes {x}?"]),
    (r".*\b(estoy|soy)\s+(.*)",                    ["¿Desde cuándo estás {x}?"]),
    (r".*\b(no puedo|no pude|no logro)\s+(.*)",    ["¿Qué te impide {x}?"]),
    (r".*\b(madre|padre|familia|hermano|hermana)\b.*", ["Háblame más de tu familia."]),
    (r".*\b(hola|buenas|hey|que tal)\b.*",         ["Hola, ¿en qué piensas hoy?"]),
    (r".*",                                        ["Cuéntame más sobre eso."])
]
def eliza_reply(q_norm: str):
    for pat, replies in ELIZA_RULES:
        m = re.match(pat, q_norm)
        if m:
            frag = m.group(m.lastindex) if m.lastindex else ""
            frag = reflect(frag)
            return replies[0].replace("{x}", frag)
    return "Cuéntame más…"

# ---------------- Memoria por sesión ----------------
class Memory:
    def __init__(self): self.hist = []
    def add(self, u, b):
        self.hist.append((u,b))
        if len(self.hist) > 20: self.hist.pop(0)
    def last_user(self): return self.hist[-1][0] if self.hist else ""

def generate_reply(text, mem: Memory):
    q_norm = normalize(text)

    ok, r = try_parse_math(q_norm)
    if ok: return r

    if q_norm in KB:
        return KB[q_norm]

    r = rule_intents_json(text)
    if r: return r

    return eliza_reply(q_norm)

# ---------------- Servidor TCP ----------------
def client_thread(conn, addr):
    mem = Memory()
    try:
        buffer = ""
        while True:
            data = conn.recv(4096)
            if not data: break
            buffer += data.decode("utf-8", errors="ignore")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                text = line.strip()
                if not text: continue
                if normalize(text) in ("salir","exit","quit"):
                    conn.sendall("Conexión cerrada. ¡Hasta luego!\n".encode("utf-8"))
                    return
                reply = generate_reply(text, mem)
                mem.add(text, reply)
                conn.sendall((reply+"\n").encode("utf-8"))
    except Exception:
        pass
    finally:
        conn.close()

def run():
    print(f"[MS.SMITH] Escuchando en {HOST}:{PORT}")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen()
        while True:
            conn, addr = s.accept()
            threading.Thread(target=client_thread, args=(conn, addr), daemon=True).start()

if __name__ == "__main__":
    run()
