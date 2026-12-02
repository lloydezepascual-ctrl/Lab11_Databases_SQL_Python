import os
import sqlite3
from flask import Flask, flash, redirect, render_template_string, request, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "dev-secret-key"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "profile_management.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png"}
ALLOWED_MIMETYPES = {"image/jpeg", "image/png"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                display_name TEXT NOT NULL,
                image_filename TEXT
            )
        """)
        existing = conn.execute("SELECT id FROM users WHERE id = 1").fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO users (id, display_name, image_filename) VALUES (?, ?, ?)",
                (1, "Student User", None),
            )
        conn.commit()


def is_allowed_file(file_storage):
    if not file_storage or not file_storage.filename:
        return False
    filename = file_storage.filename
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    mime = (file_storage.mimetype or "").lower()
    return ext in ALLOWED_EXTENSIONS and mime in ALLOWED_MIMETYPES


HTML_TEMPLATE = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Profile Management</title>
</head>
<body>
  {% with messages = get_flashed_messages() %}
    {% if messages %}
      <ul>
        {% for msg in messages %}
          <li>{{ msg }}</li>
        {% endfor %}
      </ul>
    {% endif %}
  {% endwith %}

  <h1>Dashboard</h1>
  <p><strong>Display Name:</strong> {{ user['display_name'] }}</p>
  {% if user['image_filename'] %}
    <p>
      <img src="{{ url_for('static', filename='uploads/' + user['image_filename']) }}" alt="Profile Picture" width="150">
    </p>
  {% else %}
    <p><em>No profile picture uploaded yet.</em></p>
  {% endif %}

  <hr>
  <h2>Update Profile</h2>
  <form method="POST" enctype="multipart/form-data">
    <label for="display_name">Display Name:</label><br>
    <input type="text" id="display_name" name="display_name" value="{{ user['display_name'] }}" required><br><br>

    <label for="profile_image">Profile Picture (.jpg, .jpeg, .png):</label><br>
    <input type="file" id="profile_image" name="profile_image" accept=".jpg,.jpeg,.png"><br><br>

    <button type="submit">Save Profile</button>
  </form>
</body>
</html>
"""


@app.route("/profile", methods=["GET", "POST"])
def profile():
    current_user_id = 1
    with get_db() as conn:
        if request.method == "POST":
            new_name = request.form.get("display_name", "").strip()
            uploaded_file = request.files.get("profile_image")

            if not new_name:
                flash("Display name cannot be empty.")
                return redirect(url_for("profile"))

            saved_filename = None
            if uploaded_file and uploaded_file.filename:
                if not is_allowed_file(uploaded_file):
                    flash("Invalid file format. Only .jpg, .jpeg, and .png are allowed.")
                    return redirect(url_for("profile"))

                clean_name = secure_filename(uploaded_file.filename)
                saved_filename = f"user_{current_user_id}_{clean_name}"
                save_path = os.path.join(UPLOAD_FOLDER, saved_filename)
                uploaded_file.save(save_path)

                conn.execute(
                    "UPDATE users SET display_name = ?, image_filename = ? WHERE id = ?",
                    (new_name, saved_filename, current_user_id),
                )
            else:
                conn.execute(
                    "UPDATE users SET display_name = ? WHERE id = ?",
                    (new_name, current_user_id),
                )

            conn.commit()
            flash("Profile updated successfully!")
            return redirect(url_for("profile"))

        user = conn.execute(
            "SELECT id, display_name, image_filename FROM users WHERE id = ?",
            (current_user_id,),
        ).fetchone()

    return render_template_string(HTML_TEMPLATE, user=user)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)