import os
import requests
from flask import Flask, request
from flask_socketio import SocketIO, emit
from dotenv import load_dotenv

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENROUTER_KEY = os.getenv("OPENROUTER_KEY")  # Ta clé Groq ici

app = Flask(_name_)
socketio = SocketIO(app, cors_allowed_origins="*")

context_history = {}

def generate_ai_response(user_id, message):
    url = "https://api.groq.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_KEY}",
        "Content-Type": "application/json"
    }
    history = context_history.get(user_id, [])
    history.append({"role": "user", "content": message})
    payload = {
        "model": "mixtral",
        "messages": history,
        "stream": False
    }
    response = requests.post(url, headers=headers, json=payload)
    data = response.json()
    reply = data['choices'][0]['message']['content']
    history.append({"role": "assistant", "content": reply})
    context_history[user_id] = history[-10:]
    return reply

@app.route('/webhook', methods=['POST'])
def webhook():
    data = request.json
    if "message" in data:
        chat_id = data["message"]["chat"]["id"]
        text = data["message"].get("text", "")
        if text:
            reply = generate_ai_response(chat_id, text)
            requests.post(
                f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage",
                json={"chat_id": chat_id, "text": reply}
            )
            socketio.emit('new_message', {"chat_id": chat_id, "user_message": text, "bot_reply": reply})
    return {"ok": True}

@app.route('/')
def index():
    return """
    <!DOCTYPE html>
    <html>
    <head><title>Telegram AI Bot Dashboard</title></head>
    <body>
    <h1>Dashboard</h1>
    <ul id="messages"></ul>
    <script src="https://cdn.socket.io/4.7.1/socket.io.min.js"></script>
    <script>
      const socket = io();
      const ul = document.getElementById('messages');
      socket.on('new_message', data => {
        const li = document.createElement('li');
        li.textContent = `User: data.user_message | Bot:{data.bot_reply}`;
        ul.appendChild(li);
      });
    </script>
    </body>
    </html>
    """

if _name_ == '_main_':
    socketio.run(app, host='0.0.0.0', port=int(os.getenv("PORT", 5000)))
