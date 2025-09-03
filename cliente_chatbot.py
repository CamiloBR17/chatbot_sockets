# cliente_chatbot.py
import socket

HOST = "127.0.0.1"
PORT = 65432

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect((HOST, PORT))
    try:
        bienvenida = s.recv(4096).decode("utf-8", errors="ignore")
        if bienvenida:
            print(bienvenida.strip())
    except Exception:
        pass

    while True:
        msg = input("Tú> ")
        s.sendall((msg + "\n").encode("utf-8"))
        if msg.lower() == "salir":
            try:
                final = s.recv(4096).decode("utf-8", errors="ignore").strip()
                if final:
                    print("Bot>", final)
            except Exception:
                pass
            break
        data = s.recv(4096)
        if not data:
            print("[CLIENTE] Conexión cerrada por el servidor.")
            break
        print("Bot>", data.decode("utf-8", errors="ignore").strip())
