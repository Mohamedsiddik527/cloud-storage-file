from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
CORS(app)

# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

UPLOAD_FOLDER = "uploads"
DATABASE = "files.db"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

ALLOWED_EXTENSIONS = {
    "pdf",
    "jpg",
    "jpeg",
    "png",
    "gif",
    "webp",
    "txt",
    "doc",
    "docx",
    "xls",
    "xlsx",
    "zip",
    "rar",
    "mp3",
    "mp4"
}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_database():

    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            file_size INTEGER NOT NULL,
            file_type TEXT,
            uploaded_at TEXT NOT NULL,
            share_code TEXT UNIQUE
        )
    """)

    db.commit()
    db.close()


# --------------------------------------------------
# FILE VALIDATION
# --------------------------------------------------

def allowed_file(filename):

    if "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    return extension in ALLOWED_EXTENSIONS


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    return """
    <h1>CloudBox Backend</h1>
    <p>Backend is running successfully.</p>
    """


# --------------------------------------------------
# UPLOAD FILE
# --------------------------------------------------

@app.route("/api/upload", methods=["POST"])
def upload_file():

    if "file" not in request.files:

        return jsonify({
            "success": False,
            "message": "No file selected."
        }), 400


    file = request.files["file"]


    if file.filename == "":

        return jsonify({
            "success": False,
            "message": "No file selected."
        }), 400


    if not allowed_file(file.filename):

        return jsonify({
            "success": False,
            "message": "File type is not allowed."
        }), 400


    # Check file size
    file.seek(0, os.SEEK_END)

    file_size = file.tell()

    file.seek(0)


    if file_size > MAX_FILE_SIZE:

        return jsonify({
            "success": False,
            "message": "File size must be less than 10 MB."
        }), 400


    # Original filename
    original_name = secure_filename(file.filename)


    # Generate unique filename
    extension = ""

    if "." in original_name:
        extension = "." + original_name.rsplit(".", 1)[1]


    stored_name = str(uuid.uuid4()) + extension


    # Save file
    file_path = os.path.join(
        UPLOAD_FOLDER,
        stored_name
    )

    file.save(file_path)


    # Generate share code
    share_code = uuid.uuid4().hex[:10]


    # Save information in database
    db = get_db()

    db.execute("""
        INSERT INTO files
        (
            original_name,
            stored_name,
            file_size,
            file_type,
            uploaded_at,
            share_code
        )
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        original_name,
        stored_name,
        file_size,
        file.content_type,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        share_code
    ))

    db.commit()

    file_id = db.execute(
        "SELECT last_insert_rowid()"
    ).fetchone()[0]

    db.close()


    return jsonify({

        "success": True,

        "message": "File uploaded successfully!",

        "file": {
            "id": file_id,
            "name": original_name,
            "size": file_size,
            "type": file.content_type,
            "uploaded_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "share_code": share_code
        }

    }), 201


# --------------------------------------------------
# GET ALL FILES
# --------------------------------------------------

@app.route("/api/files", methods=["GET"])
def get_files():

    db = get_db()

    rows = db.execute("""
        SELECT
            id,
            original_name,
            file_size,
            file_type,
            uploaded_at,
            share_code
        FROM files
        ORDER BY id DESC
    """).fetchall()

    db.close()


    files = []


    for row in rows:

        files.append({

            "id": row["id"],

            "name": row["original_name"],

            "size": row["file_size"],

            "type": row["file_type"],

            "uploaded_at": row["uploaded_at"],

            "share_code": row["share_code"]

        })


    return jsonify({

        "success": True,

        "files": files

    })


# --------------------------------------------------
# DOWNLOAD FILE
# --------------------------------------------------

@app.route("/api/files/<int:file_id>/download", methods=["GET"])
def download_file(file_id):

    db = get_db()

    file = db.execute("""
        SELECT *
        FROM files
        WHERE id = ?
    """, (file_id,)).fetchone()

    db.close()


    if not file:

        return jsonify({
            "success": False,
            "message": "File not found."
        }), 404


    file_path = os.path.join(
        UPLOAD_FOLDER,
        file["stored_name"]
    )


    if not os.path.exists(file_path):

        return jsonify({
            "success": False,
            "message": "Physical file not found."
        }), 404


    return send_from_directory(
        UPLOAD_FOLDER,
        file["stored_name"],
        as_attachment=True,
        download_name=file["original_name"]
    )


# --------------------------------------------------
# VIEW FILE
# --------------------------------------------------

@app.route("/api/files/<int:file_id>/view", methods=["GET"])
def view_file(file_id):

    db = get_db()

    file = db.execute("""
        SELECT *
        FROM files
        WHERE id = ?
    """, (file_id,)).fetchone()

    db.close()


    if not file:

        return jsonify({
            "success": False,
            "message": "File not found."
        }), 404


    file_path = os.path.join(
        UPLOAD_FOLDER,
        file["stored_name"]
    )


    if not os.path.exists(file_path):

        return jsonify({
            "success": False,
            "message": "File not found."
        }), 404


    return send_from_directory(
        UPLOAD_FOLDER,
        file["stored_name"],
        mimetype=file["file_type"]
    )


# --------------------------------------------------
# DELETE FILE
# --------------------------------------------------

@app.route("/api/files/<int:file_id>", methods=["DELETE"])
def delete_file(file_id):

    db = get_db()

    file = db.execute("""
        SELECT *
        FROM files
        WHERE id = ?
    """, (file_id,)).fetchone()


    if not file:

        db.close()

        return jsonify({
            "success": False,
            "message": "File not found."
        }), 404


    file_path = os.path.join(
        UPLOAD_FOLDER,
        file["stored_name"]
    )


    # Delete physical file
    if os.path.exists(file_path):

        os.remove(file_path)


    # Delete database record
    db.execute("""
        DELETE FROM files
        WHERE id = ?
    """, (file_id,))

    db.commit()

    db.close()


    return jsonify({

        "success": True,

        "message": "File deleted successfully!"

    })


# --------------------------------------------------
# SHARE FILE
# --------------------------------------------------

@app.route("/api/files/<int:file_id>/share", methods=["GET"])
def share_file(file_id):

    db = get_db()

    file = db.execute("""
        SELECT *
        FROM files
        WHERE id = ?
    """, (file_id,)).fetchone()

    db.close()


    if not file:

        return jsonify({
            "success": False,
            "message": "File not found."
        }), 404


    share_link = (
        request.host_url.rstrip("/")
        + "/share/"
        + file["share_code"]
    )


    return jsonify({

        "success": True,

        "file_name": file["original_name"],

        "share_link": share_link

    })


# --------------------------------------------------
# SHARE LINK
# --------------------------------------------------

@app.route("/share/<share_code>", methods=["GET"])
def shared_file(share_code):

    db = get_db()

    file = db.execute("""
        SELECT *
        FROM files
        WHERE share_code = ?
    """, (share_code,)).fetchone()

    db.close()


    if not file:

        return """
        <h2>File not found</h2>
        <p>This share link is invalid.</p>
        """, 404


    file_path = os.path.join(
        UPLOAD_FOLDER,
        file["stored_name"]
    )


    if not os.path.exists(file_path):

        return """
        <h2>File not found</h2>
        <p>The file is no longer available.</p>
        """, 404


    return send_from_directory(
        UPLOAD_FOLDER,
        file["stored_name"],
        as_attachment=True,
        download_name=file["original_name"]
    )


# --------------------------------------------------
# STORAGE INFORMATION
# --------------------------------------------------

@app.route("/api/storage", methods=["GET"])
def storage_info():

    db = get_db()

    result = db.execute("""
        SELECT
            COUNT(*) AS total_files,
            COALESCE(SUM(file_size), 0) AS total_size
        FROM files
    """).fetchone()

    db.close()


    return jsonify({

        "success": True,

        "total_files": result["total_files"],

        "total_size": result["total_size"],

        "max_storage": 10 * 1024 * 1024 * 1024

    })


# --------------------------------------------------
# START SERVER
# --------------------------------------------------

if __name__ == "__main__":

    init_database()

    print("")
    print("===================================")
    print("       CloudBox Backend")
    print("===================================")
    print("Server: http://127.0.0.1:5000")
    print("Storage: Local uploads folder")
    print("Database: SQLite")
    print("===================================")
    print("")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )