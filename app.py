from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_socketio import SocketIO, join_room, leave_room, emit
import mysql.connector
from datetime import datetime
from dotenv import load_dotenv
import os

load_dotenv() 

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "dev_secret_key")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")


DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASS", ""),
    "database": os.getenv("DB_NAME", "chatapp")
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

# Routes 
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password") 
        if not username or not password:
            flash("Enter username and password.")
            return redirect(url_for("signup"))
        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO users (username, password) VALUES (%s, %s)", (username, password))
            conn.commit()
            flash("Signup successful. Please sign in.")
            return redirect(url_for("signin"))
        except mysql.connector.errors.IntegrityError:
            flash("Username already exists.")
            return redirect(url_for("signup"))
        finally:
            cursor.close()
            conn.close()
    return render_template("signup.html")

@app.route("/signin", methods=["GET","POST"])
def signin():
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password")
        conn = get_db()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        if user:
            session["username"] = user["username"]
            flash("Signed in.")
            return redirect(url_for("rooms"))
        else:
            flash("Invalid credentials.")
            return redirect(url_for("signin"))
    return render_template("signin.html")

@app.route("/signout")
def signout():
    session.pop("username", None)
    flash("Signed out.")
    return redirect(url_for("home"))

@app.route("/rooms", methods=["GET","POST"])
def rooms():
    if "username" not in session:
        flash("Please sign in to view rooms.")
        return redirect(url_for("signin"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    if request.method == "POST":
        room_name = request.form.get("room_name").strip()
        if room_name:
            try:
                cursor.execute("INSERT INTO rooms (name, created_by) VALUES (%s, %s)", (room_name, session["username"]))
                conn.commit()
                flash(f"Room '{room_name}' created.")
            except mysql.connector.errors.IntegrityError:
                flash("Room name already exists.")
    cursor.execute("SELECT * FROM rooms ORDER BY created_at DESC")
    rooms = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template("rooms.html", rooms=rooms, username=session["username"])

@app.route("/chat/<room_name>")
def chat(room_name):
    if "username" not in session:
        flash("Please sign in to join a room.")
        return redirect(url_for("signin"))
    return render_template("chat.html", room_name=room_name, username=session["username"])

# Socket.IO 
@socketio.on("join")
def handle_join(data):
    username = data.get("username")
    room = data.get("room")
    join_room(room)
    timestamp = datetime.now().strftime("%H:%M")
    emit("status", {"msg": f"{username} has joined the room.", "time": timestamp}, room=room)

@socketio.on("message")
def handle_message(data):
    username = data.get("username")
    room = data.get("room")
    msg = data.get("msg")
    timestamp = datetime.now().strftime("%H:%M")
    emit("message", {"username": username, "msg": msg, "time": timestamp}, room=room)

@socketio.on("leave")
def handle_leave(data):
    username = data.get("username")
    room = data.get("room")
    leave_room(room)
    timestamp = datetime.now().strftime("%H:%M")
    emit("status", {"msg": f"{username} has left the room.", "time": timestamp}, room=room)

@socketio.on('create_poll')
def handle_create_poll(data):
    room = data['room']
    question = data['question']
    options = data['options']
    
    poll = {
        'question': question,
        'options': options
    }
    
    emit('new_poll', poll, room=room)


if __name__ == "__main__":
      socketio.run(app, host="0.0.0.0", port=5000, debug=True, allow_unsafe_werkzeug=True)




