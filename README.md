MS.SMITH — ChatBot Web (Flask) + Sockets + Juegos IA
Interfaz web estilo Copilot/ChatGPT que conversa con un servidor de sockets (V2 / V3+ELIZA) y puede abrir juegos con IA:

- Tres Rayas (minimax + poda α-β) → /tres_rayas
- Ajedrez (minimax + poda α-β, versión lite) → /ajedrez

Tema claro, avatar animado, memoria simple de sesión y UI moderna tipo asistente.
Requisitos
Python 3.10+
Recomendado: entorno virtual (venv)
Librerías necesarias: Flask, waitress (opcional para producción)
Instalación rápida:

pip install -r requirements.txt
Estructura del proyecto

chatbot_sockets/
├─ backend/
│  ├─ servidor_chatbot_v2.py        # KB (50 pares) + operaciones aritméticas
│  ├─ servidor_chatbot_v3_eliza.py  # V2 + fallback ELIZA
│  └─ base_conocimiento.json        # (opcional) KB externa
├─ webapp/
│  ├─ web_chatbot.py                # Flask (chat web + rutas a juegos)
│  ├─ templates/
│  │  ├─ index.html        # Chat principal (UI moderna)
│  │  ├─ tres_rayas.html   # Juego Tres en Raya
│  │  └─ ajedrez.html      # Juego de ajedrez (JS local inline)
│  └─ static/
│     ├─ css/
│     │  ├─ style.css
│     │  └─ tres_rayas.css
│     └─ js/
│        └─ game.js        # Lógica IA de Tres Rayas (minimax + α-β)
├─ assets/
│  └─ avatar.gif           # Avatar animado del bot
├─ gui_desktop/            # (opcional) Interfaz Tkinter para cliente sockets
└─ README.md

Ejecución (Windows PowerShell)

1️⃣ Activar entorno virtual:
& ".\.venv\Scripts\Activate.ps1"

2️⃣ Iniciar servidor sockets (elige uno):
python .\backend\servidor_chatbot_v2.py
python .\backend\servidor_chatbot_v3_eliza.py

3️⃣ Ejecutar interfaz web:
python .\webapp\web_chatbot.py

4️⃣ Abrir navegador:
http://127.0.0.1:5000/
http://127.0.0.1:5000/tres_rayas
http://127.0.0.1:5000/ajedrez

Uso desde el Chat

- "jugar tres rayas", "vamos a jugar tres rayas" → abre /tres_rayas
- "juguemos ajedrez", "abrir ajedrez" → abre /ajedrez
- "¿cuánto es 12 por 7?" → calcula operación
- "¿qué es un socket?" → responde desde la base de conocimientos
- Frases abiertas (modo ELIZA, V3) → respuestas tipo terapeuta

Detalles técnicos

Chat Web (Flask):
- Mantiene memoria de sesión.
- Conecta al servidor sockets (127.0.0.1:65432).
- Si el servidor no está activo, muestra “Conectado a MS.SMITH.”.

Tres Rayas:
- IA con minimax + poda α-β (static/js/game.js).
- Estilo moderno (static/css/tres_rayas.css).

Ajedrez (Lite):
- Totalmente offline.
- Código JS inline (ajedrez.html).
- Sin enroque ni en-passant; promoción a dama.

Solución de problemas

- Chat no responde: verifica que el servidor esté ejecutándose.
- WinError 10061: el puerto 65432 no está escuchando.
- Ajedrez no carga: recarga /ajedrez con Ctrl+F5.
- Tres Rayas no abre: revisa consola Flask y pop-ups del navegador.

Producción (opcional con Waitress)

pip install waitress
python -m waitress --listen=0.0.0.0:5000 webapp.web_chatbot:app

Créditos

Proyecto académico para Ingeniería de Sistemas Basadas en el Conocimiento.
Chat web + integración sockets + IA en juegos (minimax + α-β).
Diseño inspirado en asistentes modernos como Copilot y ChatGPT.

