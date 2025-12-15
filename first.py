from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import json
import os
import hashlib
from gtts import gTTS

app = Flask(__name__)
app.secret_key = "change_this_secret_key"

USER_FILE = "users.json"

# Ensure static folder exists
os.makedirs("static", exist_ok=True)

# ---------------- ROLE QUESTIONS ---------------- #

ROLE_QUESTIONS = {
    "general": [
        {
            "question": "Tell me about yourself.",
            "ideal": "Give a short professional introduction, your skills, and career goals."
        },
        {
            "question": "What are your strengths?",
            "ideal": "Mention 2–3 strengths relevant to the role with examples."
        },
        {
            "question": "Where do you see yourself in 5 years?",
            "ideal": "Talk about growth, learning, and contributing to the company."
        }
    ],
    "frontend": [
        {
            "question": "What is the difference between let, var and const?",
            "ideal": "let and const are block scoped, var is function scoped."
        },
        {
            "question": "What is React?",
            "ideal": "React is a JavaScript library for building user interfaces."
        }
    ]
}

# ---------------- USER HELPERS ---------------- #

def load_users():
    if not os.path.exists(USER_FILE):
        return []
    try:
        with open(USER_FILE, "r") as f:
            return json.load(f)
    except:
        return []

def save_user(email, password):
    users = load_users()
    users.append({"email": email, "password": password})
    with open(USER_FILE, "w") as f:
        json.dump(users, f, indent=2)

# ---------------- ROUTES ---------------- #

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        for user in load_users():
            if user["email"] == email and user["password"] == password:
                session["user"] = email
                return redirect(url_for("dashboard"))

        flash("Invalid login credentials")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        save_user(email, password)
        session["user"] = email
        return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", user=session["user"])


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------- INTERVIEW FLOW ---------------- #

@app.route("/set_role", methods=["POST"])
def set_role():
    data = request.get_json()
    role = data.get("role", "general")

    if role not in ROLE_QUESTIONS:
        role = "general"

    session["role"] = role
    session["index"] = 0
    session["answers"] = []

    first_question = ROLE_QUESTIONS[role][0]["question"]

    return jsonify({
        "question": first_question,
        "ai_reply": f"Let's start your {role} interview. {first_question}"
    })


@app.route("/process_audio", methods=["POST"])
def process_audio():
    """
    ⚠️ RENDER SAFE VERSION
    Mic + speech recognition removed
    Demo transcript used instead
    """

    if "role" not in session:
        return jsonify({"error": "Interview not started"}), 400

    role = session["role"]
    index = session["index"]
    questions = ROLE_QUESTIONS[role]

    # 🔹 DEMO TRANSCRIPT (SAFE FOR CLOUD)
    transcript = "This is a demo user answer."

    q_data = questions[index]
    session["answers"].append({
        "question": q_data["question"],
        "answer": transcript,
        "ideal": q_data["ideal"]
    })

    index += 1
    session["index"] = index

    if index < len(questions):
        ai_reply = questions[index]["question"]
        done = False
    else:
        ai_reply = "Your interview is complete. You can view the summary now."
        done = True

    # Generate AI voice reply
    tts = gTTS(text=ai_reply, lang="en")
    audio_file = "static/ai_reply.mp3"
    tts.save(audio_file)

    return jsonify({
        "transcript": transcript,
        "ai_reply": ai_reply,
        "audio_url": f"/static/ai_reply.mp3?v={hashlib.md5(ai_reply.encode()).hexdigest()}",
        "done": done
    })


@app.route("/summary")
def summary():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("summary.html", answers=session.get("answers", []))


# ---------------- ERRORS ---------------- #

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("500.html"), 500


# ---------------- MAIN ---------------- #

if __name__ == "__main__":
    app.run(debug=True)
