# -*- coding: utf-8 -*-
"""
servidor_chatbot_v2.py
Servidor TCP para un chatbot con:
  - Base de conocimientos (50 pares)
  - Operaciones básicas en lenguaje natural: suma, resta, multiplicación y división
    Ejemplos:
      "¿Cuánto es 2 más dos?"
      "15 menos 7"
      "3 por cuatro"
      "20 dividido entre 5"
      "100/4"
"""
import socket
import re

HOST = "127.0.0.1"
PORT = 65432

# ---------- Normalización ----------
def normalize(text: str) -> str:
    text = text.lower().strip()
    trans = str.maketrans("áéíóúüñ¿¡?", "aeiouun???")
    text = text.translate(trans)
    # quitamos signos (dejamos + - * x /)
    text = re.sub(r"[,.;:!¡¿?\(\)\[\]\{\}]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

# ---------- Números en español (0-99) ----------
UNITS = {"cero":0,"uno":1,"una":1,"un":1,"dos":2,"tres":3,"cuatro":4,"cinco":5,"seis":6,"siete":7,"ocho":8,"nueve":9}
TEENS = {"diez":10,"once":11,"doce":12,"trece":13,"catorce":14,"quince":15,"dieciseis":16,"diecisiete":17,"dieciocho":18,"diecinueve":19}
TENS = {"veinte":20,"treinta":30,"cuarenta":40,"cincuenta":50,"sesenta":60,"setenta":70,"ochenta":80,"noventa":90}
SPECIAL_21_29 = {
    "veintiuno":21,"veintiun":21,"veinteyuno":21,"veintidos":22,"veintedos":22,
    "veintitres":23,"veinticuatro":24,"veinticinco":25,"veintiseis":26,
    "veintisiete":27,"veintiocho":28,"veintinueve":29
}

def words_to_int(words):
    """Convierte tokens a número (0-99) o dígitos. Devuelve float o None."""
    if not words:
        return None
    joined = "".join(words)
    # ¿son dígitos?
    try:
        if "." in joined or "," in joined:
            joined = joined.replace(",", ".")
            return float(joined)
        return float(int(joined))
    except ValueError:
        pass
    # palabras simples
    if len(words) == 1:
        w = words[0]
        if w in SPECIAL_21_29: return float(SPECIAL_21_29[w])
        if w in UNITS: return float(UNITS[w])
        if w in TEENS: return float(TEENS[w])
        if w in TENS: return float(TENS[w])
        return None
    # "treinta y dos" / "treinta y 2"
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
    # fallback: intenta primer token como dígito
    try:
        return float(int(words[0]))
    except ValueError:
        return None

# ---------- Parser aritmético ----------
OPS = {
    "+": "suma",
    "mas": "suma", "suma": "suma", "sumado": "suma",
    "-": "resta", "menos": "resta", "resta": "resta",
    "*": "mult", "x": "mult", "por": "mult", "multiplicado": "mult", "veces": "mult",
    "/": "div", "entre": "div", "dividido": "div", "division": "div", "sobre": "div"
}

def try_parse_math(q_norm: str):
    """Detecta 'a op b' con palabras o símbolos. Retorna (True, respuesta) o (False, None)."""
    # quita prefijos comunes
    q = q_norm
    for prefix in ("cuanto es", "cuantos son", "cual es", "resultado de", "resuelve"):
        if q.startswith(prefix):
            q = q[len(prefix):].strip()

    tokens = q.split()

    # 1) operadores pegados: "100/4"
    for i, t in enumerate(tokens):
        for sym in ["+","-","*","x","/"]:
            if sym in t and t.count(sym) == 1 and len(t) > 1:
                left, right = t.split(sym)
                if left and right:
                    return compute_from_sides(left, right, sym)

    # 2) operador como palabra/símbolo separado
    op_pos = None; op_kind = None
    for i, t in enumerate(tokens):
        if t in OPS:
            op_pos = i; op_kind = OPS[t]
            break
    if op_pos is None:
        # patrón especial "dividido entre"
        if "dividido entre" in q:
            sides = q.split("dividido entre")
            return compute_from_sides(sides[0], sides[1], "/")
        return (False, None)

    left_tokens  = [t for t in tokens[:op_pos] if t not in ("que","es")]
    right_tokens = [t for t in tokens[op_pos+1:] if t not in ("que","es")]

    # "dividido entre"
    if tokens[op_pos] in ("dividido","division") and right_tokens and right_tokens[0] == "entre":
        right_tokens = right_tokens[1:]
        op_kind = "div"

    a = words_to_int(left_tokens)
    b = words_to_int(right_tokens)
    if a is None or b is None:
        return (False, None)

    try:
        if   op_kind == "suma": r = a + b
        elif op_kind == "resta": r = a - b
        elif op_kind == "mult": r = a * b
        elif op_kind == "div":
            if b == 0: return (True, "No puedo dividir entre cero.")
            r = a / b
        else: return (False, None)
    except Exception as e:
        return (True, f"Ocurrió un error al calcular: {e}")

    r_txt = str(int(r)) if abs(r - int(r)) < 1e-9 else f"{r:.6f}".rstrip("0").rstrip(".")
    return (True, f"El resultado es {r_txt}.")

def compute_from_sides(left_str, right_str, sym):
    a = words_to_int(left_str.strip().split())
    b = words_to_int(right_str.strip().split())
    if a is None or b is None:
        return (False, None)
    if sym == "+": r = a + b
    elif sym == "-": r = a - b
    elif sym in ("*","x"): r = a * b
    elif sym == "/":
        if b == 0: return (True, "No puedo dividir entre cero.")
        r = a / b
    else:
        return (False, None)
    r_txt = str(int(r)) if abs(r - int(r)) < 1e-9 else f"{r:.6f}".rstrip("0").rstrip(".")
    return (True, f"El resultado es {r_txt}.")

# ---------- Base de conocimientos (EXACTAMENTE 50) ----------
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
assert len(KB) == 50, f"KB debe tener 50, tiene {len(KB)}"

# ---------- Servidor ----------
def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, PORT))
        s.listen(1)
        print(f"[SERVIDOR V2] Escuchando en {HOST}:{PORT} ...")
        conn, addr = s.accept()
        print(f"[SERVIDOR V2] Cliente conectado desde {addr}")
        with conn:
            conn.sendall("Bienvenido al Chatbot V2. Pregunta algo o realiza una operación. Escribe 'salir' para terminar.\n".encode("utf-8"))
            while True:
                data = conn.recv(4096)
                if not data:
                    print("[SERVIDOR V2] Cliente desconectado.")
                    break
                recibido = data.decode("utf-8", errors="ignore").strip()
                q_norm = normalize(recibido)

                if q_norm in ("salir","exit","quit"):
                    conn.sendall("Conexión cerrada. ¡Hasta luego!\n".encode("utf-8"))
                    break

                # 1) Operación matemática
                ok, respuesta = try_parse_math(q_norm)
                if ok:
                    conn.sendall((respuesta + "\n").encode("utf-8"))
                    continue

                # 2) Base de conocimientos
                if q_norm in KB:
                    conn.sendall((KB[q_norm] + "\n").encode("utf-8"))
                else:
                    conn.sendall("No lo se. Intenta otra pregunta o una operación (ej. '3 por cuatro').\n".encode("utf-8"))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[SERVIDOR V2] Interrumpido por el usuario.")
