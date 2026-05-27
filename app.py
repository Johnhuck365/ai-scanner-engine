import threading
import asyncio
import time
import os
import sqlite3
import google.generativeai as genai
from flask import Flask, render_template_string, request, redirect, url_for
from telegram import Update, Bot
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

# ==========================================
# 1. LIVE SERVER CONFIGURATION
# ==========================================
BOT_TOKEN = "8981561047:AAF5WPHftKPeuUnKcFZI6Ov6QI3JlRt5rog"
DEVELOPER_CHAT_ID = -1003942699470  
API_KEY = "YOUR_GEMINI_API_KEY"  # Replace with your actual Gemini API Key

genai.configure(api_key=API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

app = Flask(__name__)

# ==========================================
# 2. ZERO-LOSS DATABASE ARCHITECTURE
# ==========================================
def init_db():
    with sqlite3.connect('scanner_data.db', timeout=30) as conn:
        c = conn.cursor()
        c.execute("PRAGMA journal_mode=WAL;")
        c.execute("PRAGMA synchronous=NORMAL;")
        c.execute('''CREATE TABLE IF NOT EXISTS web_comments
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, text TEXT, ai_analysis TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS telegram_messages
                     (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, text TEXT, analysis TEXT, priority TEXT)''')

init_db()

# ==========================================
# 3. FRONTEND DASHBOARD LAYOUT
# ==========================================
frontend_layout = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Smart AI Scanner Dashboard</title>
    <style>
        body { background: #121212; color: #e0e0e0; font-family: 'Segoe UI', sans-serif; padding: 20px; margin: 0; }
        .container { max-width: 900px; margin: auto; }
        .developer-profile { background: #1e1e24; border: 1px solid #333; padding: 20px; border-radius: 12px; margin-bottom: 25px; text-align: center; }
        .developer-profile h1 { margin: 0 0 5px 0; color: #0088cc; font-size: 28px; }
        .developer-profile p { margin: 0; color: #aaa; font-style: italic; font-size: 16px; }
        .section-box { background: #1a1a1f; border: 1px solid #2a2a30; padding: 20px; border-radius: 12px; margin-bottom: 25px; }
        h2 { margin-top: 0; color: #0088cc; border-bottom: 1px solid #333; padding-bottom: 10px; font-size: 20px; }
        .form-group { margin-bottom: 15px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; color: #ccc; }
        input[type="text"], textarea { width: 100%; padding: 12px; background: #26262b; border: 1px solid #444; border-radius: 6px; color: #fff; box-sizing: border-box; font-size: 15px; }
        textarea { height: 100px; resize: none; }
        button { background: #0088cc; color: white; border: none; padding: 12px 20px; border-radius: 6px; cursor: pointer; font-size: 16px; font-weight: bold; width: 100%; }
        .card { background: #22222b; padding: 15px; margin: 15px 0; border-radius: 8px; border-left: 5px solid #555; }
        .URGENT { border-left-color: #ff4444; background: #2d1a1a; }
        .NORMAL { border-left-color: #0088cc; }
        .SPAM { border-left-color: #ffbb33; opacity: 0.6; }
        .meta { color: #888; font-size: 13px; margin-bottom: 8px; }
        .ai-box { background: #16161a; padding: 10px; border-radius: 4px; margin-top: 10px; border: 1px dashed #444; font-size: 14px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="developer-profile">
            <h1>Yohannis Atinafu</h1>
            <p>System Developer | Zero-Loss Priority Scanner Core Engine</p>
        </div>
        <div class="section-box">
            <h2>Leave a Comment for the Developer</h2>
            <form action="/submit_comment" method="POST">
                <div class="form-group">
                    <label for="username">Your Name:</label>
                    <input type="text" id="username" name="username" placeholder="Enter your name" required>
                </div>
                <div class="form-group">
                    <label for="user_comment">Message:</label>
                    <textarea id="user_comment" name="user_comment" placeholder="Type a message..." required></textarea>
                </div>
                <button type="submit">Send to AI & Developer Group</button>
            </form>
        </div>
        <div class="section-box">
            <h2>Recent Web Comments (Persistent Storage)</h2>
            {% if not web_comments %}
                <p style="color: #666;">No web comments submitted yet.</p>
            {% else %}
                {% for comm in web_comments %}
                    <div class="card NORMAL">
                        <div class="meta">User: <strong>{{ comm.name }}</strong></div>
                        <div>Message: {{ comm.text }}</div>
                        <div class="ai-box"><strong>AI Scan Evaluation:</strong> {{ comm.ai_analysis }}</div>
                    </div>
                {% endfor %}
            {% endif %}
        </div>
        <div class="section-box">
            <h2>Live Telegram Monitor Feed (No Loss Active)</h2>
            {% if not telegram_messages %}
                <p style="color: #666;">Waiting for incoming group text transmissions...</p>
            {% else %}
                {% for msg in telegram_messages %}
                    <div class="card {{ msg.priority }}">
                        <div class="meta">Sender: <strong>{{ msg.name }}</strong> | Priority Level: {{ msg.priority }}</div>
                        <div>Text: {{ msg.text }}</div>
                        <div class="ai-box"><strong>AI Engine Priority Scan:</strong> {{ msg.analysis }}</div>
                    </div>
                {% endfor %}
            {% endif %}
        </div>
    </div>
    <script>
        setInterval(function() {
            var nameField = document.getElementById('username');
            var commentField = document.getElementById('user_comment');
            if (document.activeElement !== nameField && document.activeElement !== commentField) {
                location.reload();
            }
        }, 5000); 
    </script>
</body>
</html>
"""

# ==========================================
# 4. SECURE ROUTING ENGINE
# ==========================================
@app.route('/')
def live_dashboard():
    with sqlite3.connect('scanner_data.db', timeout=30) as conn:
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM web_comments ORDER BY id DESC LIMIT 10")
        db_comments = c.fetchall()
        c.execute("SELECT * FROM telegram_messages ORDER BY id DESC LIMIT 10")
        db_messages = c.fetchall()
    return render_template_string(frontend_layout, telegram_messages=db_messages, web_comments=db_comments)

@app.route('/submit_comment', methods=['POST'])
def submit_comment():
    username = request.form.get('username')
    comment_text = request.form.get('user_comment')
    
    if username and comment_text:
        try:
            prompt = f"A web user named {username} left this comment: '{comment_text}'."
            response = model.generate_content(prompt)
            ai_analysis = response.text
        except Exception as e:
            ai_analysis = f"AI Analysis Paused. Details: {e}"
        
        with sqlite3.connect('scanner_data.db', timeout=30) as conn:
            c = conn.cursor()
            c.execute("INSERT INTO web_comments (name, text, ai_analysis) VALUES (?, ?, ?)", 
                      (username, comment_text, ai_analysis))
        
        try:
            bot = Bot(token=BOT_TOKEN)
            alert = f"🔔 **New Dashboard Submission!**\n👤 **User:** {username}\n💬 **Message:** {comment_text}\n\n🤖 **AI Core Analysis:**\n{ai_analysis}"
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(bot.send_message(chat_id=DEVELOPER_CHAT_ID, text=alert, parse_mode="Markdown"))
            loop.close()
        except Exception as e:
            print(f"⚠️ Outbound Alert Delayed: {e}")
            
    return redirect(url_for('live_dashboard'))

# ==========================================
# 5. ASYNC TELEGRAM MONITOR ENGINE
# ==========================================
async def handle_incoming_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text: return
    user_text = update.message.text
    sender_name = update.message.from_user.first_name

    try:
        prompt = f"Analyze this message from '{sender_name}': '{user_text}'. Output exactly in this format: [PRIORITY: URGENT, NORMAL, or SPAM] - [Brief Summary]"
        response = model.generate_content(prompt)
        ai_data = response.text
        priority = "URGENT" if "URGENT" in ai_data.upper() else ("SPAM" if "SPAM" in ai_data.upper() else "NORMAL")
    except Exception as e:
        ai_data = "Saved in raw format (AI temporarily offline)."
        priority = "NORMAL"

    with sqlite3.connect('scanner_data.db', timeout=30) as conn:
        c = conn.cursor()
        c.execute("INSERT INTO telegram_messages (name, text, analysis, priority) VALUES (?, ?, ?, ?)", 
                  (sender_name, user_text, ai_data, priority))

def start_bot_polling_loop():
    bot_app = ApplicationBuilder().token(BOT_TOKEN).connect_timeout(30).read_timeout(30).build()
    bot_app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_incoming_message))
    bot_app.run_polling(stop_signals=None)

# ==========================================
# 6. DYNAMIC WEB PORT BINDING
# ==========================================
if __name__ == '__main__':
    # Cloud environments inject the PORT variable automatically
    cloud_port = int(os.environ.get("PORT", 5000))
    
    flask_thread = threading.Thread(
        target=lambda: app.run(host='0.0.0.0', port=cloud_port, debug=False, use_reloader=False), 
        daemon=True
    )
    flask_thread.start()
    
    while True:
        try:
            start_bot_polling_loop()
        except Exception as e:
            time.sleep(5)
import os

# ... your other code ...

if __name__ == '__main__':
    # This tells your app to use the port Render provides, or 5000 if it's missing
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
