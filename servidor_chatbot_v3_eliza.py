# -*- coding: utf-8 -*-
"""
servidor_chatbot_v3_eliza.py
Añade un fallback estilo ELIZA al servidor V2:
  - Primero: operación matemática
  - Luego: KB (50 pares)
  - Por último: ELIZA (patrones y reflexiones)
"""
import socket, re

HOST = "127.0.0.1"
PORT = 65432

def normalize(text: str) -> str:
    text = text.lower().strip()
    trans = str.maketrans("áéíóúüñ¿¡?", "aeiouun???")
    text = text.translate(trans)
    text = re.sub(r"[,.;:!¡¿?\(\)\[\]\{\}]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

UNITS = {"cero":0,"uno":1,"una":1,"un":1,"dos":2,"tres":3,"cuatro":4,"cinco":5,"seis":6,"siete":7,"ocho":8,"nueve":9}
TEENS = {"diez":10,"once":11,"doce":12,"trece":13,"catorce":14,"quince":15,"dieciseis":16,"diecisiete":17,"dieciocho":18,"diecinueve":19}
TENS = {"veinte":20,"treinta":30,"cuarenta":40,"cincuenta":50,"sesenta":60,"setenta":70,"ochenta":80,"noventa":90}
SPECIAL_21_29 = {
    "veintiuno":21,"veintiun":21,"veinteyuno":21,"veintidos":22,"veintedos":22,
    "veintitres":23,"veinticuatro":24,"veinticinco":25,"veintiseis":26,
    "veintisiete":27,"veintiocho":28,"veintinueve":29
}

def words_to_int(words):
    if not words:
        return None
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
    "+": "suma", "mas": "suma", "suma": "suma", "sumado": "suma",
    "-": "resta", "menos": "resta", "resta": "resta",
    "*": "mult", "x": "mult", "por": "mult", "multiplicado": "mult", "veces": "mult",
    "/": "div", "entre": "div", "dividido": "div", "division": "div", "sobre": "div"
}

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

def compute_from_sides(left_str, right_str, sym):
    a = words_to_int(left_str.strip().split())
    b = words_to_int(right_str.strip().split())
    if a is None or b is None: return (False, None)
    if   sym == "+": r = a + b
    elif sym == "-": r = a - b
    elif sym in ("*","x"): r = a * b
    elif sym == "/":
        if b == 0: return (True, "No puedo dividir entre cero.")
        r = a / b
    else: return (False, None)
    r_txt = str(int(r)) if abs(r - int(r)) < 1e-9 else f"{r:.6f}".rstrip("0").rstrip(".")
    return (True, f"El resultado es {r_txt}.")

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
    (r".*\b(necesito|necesito que)\s+(.*)",        ["¿Por qué necesitas {x}?", "¿Te ayudaría conseguir {x}?"]),
    (r".*\b(quiero|quisiera)\s+(.*)",              ["¿Por qué quieres {x}?", "¿Qué significaría para ti lograr {x}?"]),
    (r".*\b(me siento|me siento muy)\s+(.*)",      ["¿Con qué frecuencia te sientes {x}?", "¿Qué crees que causa que te sientas {x}?"]),
    (r".*\b(estoy|soy)\s+(.*)",                    ["¿Por qué estás {x}?", "¿Desde cuándo estás {x}?"]),
    (r".*\b(tengo)\s+(.*)",                        ["¿Desde cuándo tienes {x}?", "¿Cómo te hace sentir tener {x}?"]),
    (r".*\b(no puedo|no pude|no logro)\s+(.*)",    ["¿Qué te impide {x}?", "¿Has intentado otra forma de {x}?"]),
    (r".*\b(no)\s+(.*)",                           ["¿Por qué no {x}?", "¿Estás seguro de que no {x}?"]),
    (r".*\b(porque|ya que)\s+(.*)",                ["¿Esa es la razón principal?", "¿Podría haber otra razón?"]),
    (r".*\b(madre|padre|familia|hermano|hermana)\b.*", ["Háblame más de tu familia.", "¿Qué sientes respecto a tu familia?"]),
    (r".*\b(hola|buenas|hey|que tal)\b.*",         ["Hola, ¿en qué piensas hoy?", "Hola, ¿qué te gustaría explorar?"]),
]

def eliza_reply(q_norm: str):
    for pat, replies in ELIZA_RULES:
        m = re.match(pat, q_norm)
        if m:
            frag = m.group(m.lastindex) if m.lastindex else ""
            frag = reflect(frag)
            return replies[0].replace("{x}", frag)
    return "Cuéntame más sobre eso."

KB = {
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
    "que es una tupla": "Coleccion ordenada e inmutable.",
    "que es una cadena": "Texto en Python (str).",
    "que version eres": "Tercera version con fallback ELIZA (V3).",
    "cual es la capital de mexico": "Ciudad de Mexico.",
    "cual es la capital de jalisco": "Guadalajara.",
    "que es un puerto": "Numero que identifica un servicio dentro de un host.",
    "que es serializacion": "Convertir objetos a bytes.",
    "que es json": "Formato de intercambio de datos basado en texto.",
    "que es pep8": "Guia de estilo para Python.",
    "que es pep": "Propuesta de mejora de Python.",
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
assert len(KB) == 50, f"KB debe tener 50, tiene {len(KB)}"

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(1)
        print(f"[SERVIDOR V3] Escuchando en {HOST}:{PORT} ...")
        conn, addr = s.accept()
        print(f"[SERVIDOR V3] Cliente conectado desde {addr}")
        with conn:
            conn.sendall("Bienvenido al Chatbot V3 (KB + Operaciones + ELIZA). Escribe 'salir' para terminar.\n".encode("utf-8"))
            while True:
                data = conn.recv(4096)
                if not data:
                    print("[SERVIDOR V3] Cliente desconectado.")
                    break
                recibido = data.decode("utf-8", errors="ignore").strip()
                q_norm = normalize(recibido)
                if q_norm in ("salir","exit","quit"):
                    conn.sendall("Conexión cerrada. ¡Hasta luego!\n".encode("utf-8"))
                    break
                ok, respuesta = try_parse_math(q_norm)
                if ok:
                    conn.sendall((respuesta + "\n").encode("utf-8")); continue
                if q_norm in KB:
                    conn.sendall((KB[q_norm] + "\n").encode("utf-8")); continue
                conn.sendall((eliza_reply(q_norm) + "\n").encode("utf-8"))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[SERVIDOR V3] Interrumpido por el usuario.")
