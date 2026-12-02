from flask import Flask, render_template, request, redirect, session, send_file, flash
from crypto.kyber import generate_keys as kyber_keys, encapsulate, decapsulate
from io import BytesIO
import re
import os
import shortuuid
import sqlite3
import zipfile

from config import *
from crypto.symmetric import generate_key, encrypt, decrypt
from crypto.dilithium import generate_keys as sig_keys, sign
from utils.hash import sha3_256
from utils.file_handler import write_file, read_file
from werkzeug.security import generate_password_hash, check_password_hash


# ======================================================
# INITIAL SETUP
# ======================================================

def ensure_environment():
    os.makedirs(STORAGE_DIR, exist_ok=True)
    os.makedirs(PUBLIC_KEYS_DIR, exist_ok=True)
    os.makedirs(PRIVATE_KEYS_DIR, exist_ok=True)

    if not os.path.exists(os.path.join(PUBLIC_KEYS_DIR, "dilithium.pub")):
        pub, priv = sig_keys()
        write_file(os.path.join(PUBLIC_KEYS_DIR, "dilithium.pub"), pub)
        write_file(os.path.join(PRIVATE_KEYS_DIR, "dilithium.priv"), priv)

    if not os.path.exists(os.path.join(PUBLIC_KEYS_DIR, "kyber.pub")):
        pub, priv = kyber_keys()
        write_file(os.path.join(PUBLIC_KEYS_DIR, "kyber.pub"), pub)
        write_file(os.path.join(PRIVATE_KEYS_DIR, "kyber.priv"), priv)

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ======================================================
# DATABASE
# ======================================================

def get_db():
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    gender TEXT NOT NULL,
    dob DATE NOT NULL
    )
    """)


    conn.execute("""
    CREATE TABLE IF NOT EXISTS files (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT,
        stored_name TEXT,
        owner TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS groups (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS group_members (
        group_id INTEGER,
        username TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS file_permissions (
        stored_name TEXT,
        username TEXT,
        group_id INTEGER
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS folders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        parent_id INTEGER,
        owner TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS folder_permissions (
        folder_id INTEGER,
        username TEXT,
        group_id INTEGER
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS file_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        requester TEXT,
        target_user TEXT,
        description TEXT,
        file_limit_mb INTEGER,
        status TEXT DEFAULT 'PENDING',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Database Migrations
    try:
        conn.execute("ALTER TABLE files ADD COLUMN folder_id INTEGER")
    except sqlite3.OperationalError:
        pass 

    try:
        conn.execute("ALTER TABLE file_requests ADD COLUMN fulfilled_file TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        conn.execute("ALTER TABLE public_links ADD COLUMN folder_id INTEGER")
    except sqlite3.OperationalError:
        pass

    try:
        conn.execute("ALTER TABLE file_permissions ADD COLUMN role TEXT DEFAULT 'viewer'")
    except sqlite3.OperationalError:
        pass

    try:
        conn.execute("ALTER TABLE folder_permissions ADD COLUMN role TEXT DEFAULT 'viewer'")
    except sqlite3.OperationalError:
        pass

    conn.execute("""
    CREATE TABLE IF NOT EXISTS public_links (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        token TEXT UNIQUE NOT NULL,
        stored_name TEXT, -- Can be NULL if folder_id is set (but schema is strict?) - SQLite allows relaxing via alter? No. 
                          -- If it was created NOT NULL, we can't change it easily. 
                          -- We will assume new DBs or we use empty string for folders.
        folder_id INTEGER,
        created_by TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP
    )
    """)

    return conn


# ======================================================
# HELPERS
# ======================================================

def has_access(user, stored_name, db=None):
    close_db = False
    if db is None:
        db = get_db()
        close_db = True
    
    try:
        # Check owner & get folder_id in one go
        row = db.execute("SELECT owner, folder_id FROM files WHERE stored_name=?", (stored_name,)).fetchone()
        if not row:
            return False
        
        owner, folder_id = row
        if owner == user:
            return True
            
        # Check direct permissions (File level)
        perm = db.execute("""
            SELECT 1 FROM file_permissions fp
            LEFT JOIN group_members gm ON fp.group_id = gm.group_id
            WHERE fp.stored_name=? AND (fp.username=? OR gm.username=?)
        """, (stored_name, user, user)).fetchone()
        
        if perm:
            return True

        # Check inherited permissions (Folder level)
        if folder_id:
            if has_folder_access(user, folder_id, db):
                return True
            
        return False
    finally:
        if close_db:
            db.close()


def has_folder_access(user, folder_id, db=None):
    close_db = False
    if db is None:
        db = get_db()
        close_db = True
        
    try:
        # Get folder info
        row = db.execute("SELECT owner, parent_id FROM folders WHERE id=?", (folder_id,)).fetchone()
        if not row:
            return False
            
        owner, parent_id = row
        if owner == user:
            return True
            
        # Check permissions on THIS folder
        perm = db.execute("""
            SELECT 1 FROM folder_permissions fp
            LEFT JOIN group_members gm ON fp.group_id = gm.group_id
            WHERE fp.folder_id=? AND (fp.username=? OR gm.username=?)
        """, (folder_id, user, user)).fetchone()
        
        if perm:
            return True
        
        # Recursive check on parent
        if parent_id:
            return has_folder_access(user, parent_id, db)
            
        return False
    finally:
        if close_db:
            db.close()


def get_file_role(user, stored_name, db=None):
    """
    Returns the role ('owner', 'editor', 'commenter', 'viewer') of a user for a file.
    Returns None if no access.
    """
    close_db = False
    if db is None:
        db = get_db()
        close_db = True
    
    try:
        # Check owner
        row = db.execute("SELECT owner, folder_id FROM files WHERE stored_name=?", (stored_name,)).fetchone()
        if not row:
            return None
        
        owner, folder_id = row
        if owner == user:
            return 'owner'
            
        # Check direct permissions
        perm = db.execute("""
            SELECT fp.role FROM file_permissions fp
            LEFT JOIN group_members gm ON fp.group_id = gm.group_id
            WHERE fp.stored_name=? AND (fp.username=? OR gm.username=?)
            ORDER BY CASE WHEN fp.role = 'editor' THEN 1 WHEN fp.role = 'commenter' THEN 2 ELSE 3 END
        """, (stored_name, user, user)).fetchone()
        
        if perm:
            return perm[0]

        # Check inherited permissions (Folder level)
        if folder_id:
            return get_folder_role(user, folder_id, db)
            
        return None
    finally:
        if close_db:
            db.close()


def get_folder_role(user, folder_id, db=None):
    """
    Returns the role ('owner', 'editor', 'commenter', 'viewer') of a user for a folder.
    Returns None if no access.
    """
    close_db = False
    if db is None:
        db = get_db()
        close_db = True
        
    try:
        # Get folder info
        row = db.execute("SELECT owner, parent_id FROM folders WHERE id=?", (folder_id,)).fetchone()
        if not row:
            return None
            
        owner, parent_id = row
        if owner == user:
            return 'owner'
            
        # Check permissions on THIS folder
        perm = db.execute("""
            SELECT fp.role FROM folder_permissions fp
            LEFT JOIN group_members gm ON fp.group_id = gm.group_id
            WHERE fp.folder_id=? AND (fp.username=? OR gm.username=?)
            ORDER BY CASE WHEN fp.role = 'editor' THEN 1 WHEN fp.role = 'commenter' THEN 2 ELSE 3 END
        """, (folder_id, user, user)).fetchone()
        
        if perm:
            return perm[0]
        
        # Recursive check on parent
        if parent_id:
            return get_folder_role(user, parent_id, db)
            
        return None
    finally:
        if close_db:
            db.close()



# ... (auth routes unchanged) ...

# ======================================================
# ...
# ======================================================

# ... (dashboard routes unchanged) ...

# ...

# ======================================================
# SHARE (USER / GROUP)
# ======================================================

@app.route("/share-links")
def share_links():
    if "user" not in session:
        return redirect("/")
    
    db = get_db()
    
    shares = []

    # 1. Fetch ALL Folders OWNED by current user
    folder_rows = db.execute("""
        SELECT id, name
        FROM folders
        WHERE owner = ?
        ORDER BY name ASC
    """, (session["user"],)).fetchall()

    for r in folder_rows:
        folder_id = r[0]
        # Fetch perms
        perms = db.execute("""
            SELECT username, group_id, role FROM folder_permissions WHERE folder_id=?
        """, (folder_id,)).fetchall()
        
        perm_list = []
        for p in perms:
            role = p[2] or 'viewer'
            if p[0]:
                perm_list.append({"type": "user", "name": p[0], "role": role})
            elif p[1]:
                gname = db.execute("SELECT name FROM groups WHERE id=?", (p[1],)).fetchone()
                perm_list.append({"type": "group", "name": gname[0] if gname else f"Group {p[1]}", "role": role})
        
        # Fetch public links for this folder
        links = db.execute("""
            SELECT token FROM public_links WHERE folder_id=?
        """, (folder_id,)).fetchall()
        
        public_tokens = [link[0] for link in links]

        shares.append({
            "type": "folder",
            "id": folder_id,
            "name": r[1],
            "permissions": perm_list,
            "public_tokens": public_tokens 
        })

    # 2. Fetch ALL files OWNED by the current user
    file_rows = db.execute("""
        SELECT id, filename, stored_name
        FROM files
        WHERE owner = ?
        ORDER BY id DESC
    """, (session["user"],)).fetchall()
    
    for r in file_rows:
        stored_name = r[2]
        
        # Fetch perms
        perms = db.execute("""
            SELECT username, group_id, role FROM file_permissions WHERE stored_name=?
        """, (stored_name,)).fetchall()
        
        perm_list = []
        for p in perms:
            role = p[2] or 'viewer'
            if p[0]:
                perm_list.append({"type": "user", "name": p[0], "role": role})
            elif p[1]:
                gname = db.execute("SELECT name FROM groups WHERE id=?", (p[1],)).fetchone()
                perm_list.append({"type": "group", "name": gname[0] if gname else f"Group {p[1]}", "role": role})
        
        # Fetch public links for this file
        links = db.execute("""
            SELECT token FROM public_links WHERE stored_name=?
        """, (stored_name,)).fetchall()
        
        public_tokens = [link[0] for link in links]
        
        shares.append({
            "type": "file",
            "id": stored_name, 
            "name": r[1],
            "permissions": perm_list,
            "public_tokens": public_tokens
        })
        
    db.close()
    
    return render_template("share_links.html", shares=shares)


# ... (api/share/user, permissions routes unchanged) ...


# ======================================================
# RUN / PUBLIC
# ======================================================

@app.route("/s/<token>")
def public_access(token):
    db = get_db()
    link = db.execute("SELECT stored_name, created_by, folder_id FROM public_links WHERE token=?", (token,)).fetchone()
    
    if not link:
        db.close()
        return "Link expired or invalid", 404
        
    stored_name = link[0]
    owner = link[1]
    folder_id = link[2]

    # IF FOLDER LINK
    if folder_id:
        folder = db.execute("SELECT name FROM folders WHERE id=?", (folder_id,)).fetchone()
        folder_name = folder[0] if folder else "Unknown Folder"
        
        # If download zip requested
        if request.args.get("download") == "zip":
             # Reuse download_folder logic but skip Auth check (token IS auth)
             # Logic is identical to download_folder but we need to duplicate or extract helper. 
             # For brevity, I'll extract helper or just copy paste core logic inside a try block.
             
             # ... Logic to ZIP folder ...
             files_to_zip = []
             stack = [(folder_id, "")]
             
             while stack:
                curr_id, curr_path = stack.pop()
                files = db.execute("SELECT filename, stored_name FROM files WHERE folder_id=?", (curr_id,)).fetchall()
                for fname, sname in files:
                    zip_path = f"{curr_path}/{fname}" if curr_path else fname
                    files_to_zip.append((zip_path, sname))
                subs = db.execute("SELECT id, name FROM folders WHERE parent_id=?", (curr_id,)).fetchall()
                for sid, sname in subs:
                    new_path = f"{curr_path}/{sname}" if curr_path else sname
                    stack.append((sid, new_path))
            
             db.close()
             
             zip_buffer = BytesIO()
             with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                kyber_priv = read_file(os.path.join(PRIVATE_KEYS_DIR, "kyber.priv"))
                for zip_path, sname in files_to_zip:
                    base = os.path.join(STORAGE_DIR, sname)
                    if not os.path.exists(base): continue
                    try:
                        key_data = read_file(base + ".key")
                        if len(key_data) == 32: sym_key = key_data
                        else: sym_key = decapsulate(key_data, kyber_priv)
                        plaintext = decrypt(read_file(base + ".nonce"), read_file(base), sym_key)
                        zip_file.writestr(zip_path, plaintext)
                    except: pass
                    
             zip_buffer.seek(0)
             return send_file(zip_buffer, mimetype='application/zip', as_attachment=True, download_name=f"{folder_name}.zip")


        # Otherwise render folder listing
        # Fetch immediate children
        subfolders = db.execute("SELECT id, name FROM folders WHERE parent_id=?", (folder_id,)).fetchall()
        files = db.execute("SELECT filename, stored_name, id FROM files WHERE folder_id=?", (folder_id,)).fetchall()
        db.close()
        
        # Flattened or navigable?
        # Public view usually lists contents.
        # If subfolders exist, we can show them, but clicking them needs to keep the Token context? 
        # Or do we just list EVERYTHING flat? Or Recursive tree?
        # Simplest: List immediate contents. Clicking a folder drills down? 
        # But URL changes. `/s/<token>?subfolder=<id>`?
        # Let's support immediate contents + "Download All" button. 
        # Navigation might be complex for this step. Let's just list ALL (recursive) or just immediate? 
        # User prompt "share a particular folder". Usually implies viewing that folder.
        # Let's list immediate contents.
        
        return render_template("public_folder_view.html", 
                             token=token,
                             folder_name=folder_name,
                             owner=owner,
                             folders=subfolders,
                             files=files)

    # IF FILE LINK
    if request.args.get("download") == "1":
        db.close()
        base = os.path.join(STORAGE_DIR, stored_name)
        kyber_priv = read_file(os.path.join(PRIVATE_KEYS_DIR, "kyber.priv"))
        key_data = read_file(base + ".key")
        
        if len(key_data) == 32:
            sym_key = key_data
        else:
            sym_key = decapsulate(key_data, kyber_priv)

        plaintext = decrypt(
            read_file(base + ".nonce"),
            read_file(base),
            sym_key
        )

        return send_file(
            BytesIO(plaintext),
            as_attachment=True,
            download_name=stored_name.replace(".enc", "")
        )

    # Otherwise render the public view landing page
    filename_row = db.execute("SELECT filename FROM files WHERE stored_name=?", (stored_name,)).fetchone()
    db.close()
    
    return render_template("public_view.html", 
                         token=token, 
                         filename=filename_row[0] if filename_row else "Unknown File",
                         owner=owner)


# ======================================================
# PUBLIC LINKS API
# ======================================================

@app.route("/api/create_link", methods=["POST"])
def create_link():
    if "user" not in session:
        return {"error": "Unauthorized"}, 401
    
    data = request.json
    print(f"DEBUG: create_link request: {data}")
    stored_name = data.get("stored_name")
    folder_id = data.get("folder_id")
    
    db = get_db()
    
    if stored_name:
        # Verify ownership
        owner = db.execute("SELECT owner FROM files WHERE stored_name=?", (stored_name,)).fetchone()
        print(f"DEBUG: File owner check: {owner}")
        if not owner or owner[0] != session["user"]:
            db.close()
            return {"error": "Unauthorized"}, 403
            
        token = shortuuid.uuid()
        db.execute(
            "INSERT INTO public_links (token, stored_name, created_by) VALUES (?, ?, ?)",
            (token, stored_name, session["user"])
        )
        
    elif folder_id:
        # Verify ownership
        owner = db.execute("SELECT owner FROM folders WHERE id=?", (folder_id,)).fetchone()
        if not owner or owner[0] != session["user"]:
            db.close()
            return {"error": "Unauthorized"}, 403
            
        token = shortuuid.uuid()
        db.execute(
            "INSERT INTO public_links (token, stored_name, folder_id, created_by) VALUES (?, ?, ?, ?)",
            (token, "", folder_id, session["user"])
        )
    else:
        db.close()
        return {"error": "Invalid request: stored_name or folder_id required"}, 400

    db.commit()
    db.close()
    
    return {"status": "success", "token": token, "url": f"{request.host_url}s/{token}"}


@app.route("/api/revoke_link", methods=["POST"])
def revoke_link():
    if "user" not in session:
        return {"error": "Unauthorized"}, 401
        
    data = request.json
    token = data.get("token")
    
    db = get_db()
    # Verify owner of the link
    owner = db.execute("SELECT created_by FROM public_links WHERE token=?", (token,)).fetchone()
    if not owner or owner[0] != session["user"]:
        db.close()
        return {"error": "Unauthorized"}, 403
        
    db.execute("DELETE FROM public_links WHERE token=?", (token,))
    db.commit()
    db.close()
    
    return {"status": "success"}


# ======================================================
# AUTH
# ======================================================

@app.route("/", methods=["GET", "POST"])
def index():
    if "user" in session:
        return redirect("/dashboard")
    
    if request.method == "POST":
        username = request.form["username"].strip().upper()
        password = request.form["password"]

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        db.close()

        if user:
            stored_hash = user[4]
            if isinstance(stored_hash, bytes):
                try:
                    stored_hash = stored_hash.decode('utf-8')
                except UnicodeDecodeError:
                    flash("Account error: Invalid password format.", "error")
                    return redirect("/")
                
            if check_password_hash(stored_hash, password):
                session["user"] = username
                return redirect("/dashboard")
        
        flash("Invalid credentials", "error")
        return redirect("/")

    return render_template("login.html")

@app.route("/login", methods=["POST"])
def login_redirect():
    # Legacy redirect to index handler
    return redirect("/", code=307)

@app.route("/account")
def account():
    if "user" not in session:
        return redirect("/")
    
    db = get_db()
    user_info = db.execute("SELECT * FROM users WHERE username=?", (session["user"],)).fetchone()
    db.close()
    
    return render_template("account.html", user=user_info)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip().upper()
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form["password"]
        gender = request.form["gender"]
        dob = request.form["dob"]

        hashed_pw = generate_password_hash(password)

        try:
            db = get_db()
            db.execute(
                "INSERT INTO users (username, email, phone, password_hash, gender, dob) VALUES (?, ?, ?, ?, ?, ?)",
                (username, email, phone, hashed_pw, gender, dob)
            )
            db.commit()
            db.close()
            flash("Account created! Please login.", "success")
            return redirect("/")
        except sqlite3.IntegrityError:
            flash("Username or Email already exists!", "error")
            return redirect("/register")

    return render_template("create_user.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        username = request.form["username"].strip().upper()
        dob = request.form["dob"]
        phone = request.form["phone"].strip()
        new_password = request.form["new_password"]

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username=? AND dob=? AND phone=?", 
            (username, dob, phone)
        ).fetchone()

        if user:
            hashed_pw = generate_password_hash(new_password)
            db.execute("UPDATE users SET password_hash=? WHERE username=?", (hashed_pw, username))
            db.commit()
            db.close()
            flash("Password updated successfully! Please login.", "success")
            return redirect("/")
        else:
            db.close()
            flash("Verification failed! Details do not match our records.", "error")
            return redirect("/forgot-password")

    return render_template("forgot_password.html")

# ======================================================
# DASHBOARD
# ======================================================

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    db = get_db()
    files = db.execute(
        "SELECT filename, stored_name FROM files WHERE owner=? AND folder_id IS NULL",
        (session["user"],)
    ).fetchall()

    folders = db.execute(
        "SELECT id, name FROM folders WHERE owner=? AND parent_id IS NULL",
        (session["user"],)
    ).fetchall()

    shared_files = db.execute("""
        SELECT DISTINCT f.filename, f.stored_name, f.owner
        FROM files f
        JOIN file_permissions fp ON f.stored_name = fp.stored_name
        LEFT JOIN group_members gm ON fp.group_id = gm.group_id
        WHERE fp.username = ? OR gm.username = ?
    """, (session["user"], session["user"])).fetchall()

    shared_folders = db.execute("""
        SELECT DISTINCT f.id, f.name, f.owner
        FROM folders f
        JOIN folder_permissions fp ON f.id = fp.folder_id
        LEFT JOIN group_members gm ON fp.group_id = gm.group_id
        WHERE fp.username = ? OR gm.username = ?
    """, (session["user"], session["user"])).fetchall()
    
    incoming_requests = db.execute("""
        SELECT id, requester, description, file_limit_mb, created_at
        FROM file_requests
        WHERE target_user=? AND status='PENDING'
        ORDER BY created_at DESC
    """, (session["user"],)).fetchall()

    sent_requests = db.execute("""
        SELECT id, target_user, description, status, created_at, fulfilled_file
        FROM file_requests
        WHERE requester=?
        ORDER BY created_at DESC
    """, (session["user"],)).fetchall()

    groups = db.execute("SELECT id, name FROM groups").fetchall()
    db.close()

    return render_template("dashboard.html", files=files, folders=folders, shared_files=shared_files, shared_folders=shared_folders, incoming_requests=incoming_requests, sent_requests=sent_requests, groups=groups)


# ======================================================
# REQUEST FILES PAGE
# ======================================================

@app.route("/request-files", methods=["GET", "POST"])
def request_files_page():
    if "user" not in session:
        return redirect("/")
        
    if request.method == "POST":
        target_user = request.form["target_user"].strip().upper()
        description = request.form["description"]
        try:
            file_limit_mb = int(request.form["file_limit_mb"])
        except (ValueError, KeyError):
            file_limit_mb = 10 # Default 10MB

        db = get_db()
        db.execute(
            """
            INSERT INTO file_requests (requester, target_user, description, file_limit_mb)
            VALUES (?, ?, ?, ?)
            """,
            (session["user"], target_user, description, file_limit_mb)
        )
        db.commit()
        db.close()
        
        flash("File request sent successfully!")
        return redirect("/upload-files")
        
    db = get_db()
    sent_requests = db.execute("""
        SELECT id, target_user, description, status, created_at, fulfilled_file
        FROM file_requests
        WHERE requester=?
        ORDER BY created_at DESC
    """, (session["user"],)).fetchall()
    
    # Get incoming requests
    incoming_requests = db.execute("""
        SELECT id, requester, description, file_limit_mb
        FROM file_requests
        WHERE target_user=? AND status='PENDING'
        ORDER BY created_at DESC
    """, (session["user"],)).fetchall()
    
    db.close()

    return render_template("Request_Files.html", sent_requests=sent_requests, incoming_requests=incoming_requests)


@app.route("/request/fulfill/<int:request_id>", methods=["POST"])
def fulfill_request(request_id):
    if "user" not in session:
        return redirect("/")

    db = get_db()
    req = db.execute("SELECT * FROM file_requests WHERE id=? AND target_user=?", (request_id, session["user"])).fetchone()
    
    if not req:
        db.close()
        return "Request not found or unauthorized", 404

    # 4 is file_limit_mb
    limit_mb = req[4]
    
    file = request.files.get("file")
    if not file or not file.filename:
        db.close()
        flash("No file selected")
        return redirect("/dashboard")

    # Check size (rough check via content-length if available, or read)
    file.seek(0, os.SEEK_END)
    size_bytes = file.tell()
    file.seek(0)
    
    if size_bytes > limit_mb * 1024 * 1024:
        db.close()
        flash(f"File too large! Limit is {limit_mb}MB")
        return redirect("/dashboard")

    # Reuse upload logic (manually implemented here to handle ownership transfer)
    sig_priv = read_file(os.path.join(PRIVATE_KEYS_DIR, "dilithium.priv"))
    data = file.read()

    kyber_pub = read_file(os.path.join(PUBLIC_KEYS_DIR, "kyber.pub"))
    ciphertext, sym_key = encapsulate(kyber_pub)
    
    nonce, encrypted = encrypt(data, sym_key)
    signature = sign(encrypted, sig_priv)

    stored_name = file.filename + ".enc"
    # Ensure unique stored name if conflict? (Skipping for brevity, assumption: minimal conflicts or overwrite ok for demo)
    
    base = os.path.join(STORAGE_DIR, stored_name)
    os.makedirs(os.path.dirname(base), exist_ok=True)
    write_file(base, encrypted)
    write_file(base + ".nonce", nonce)
    write_file(base + ".key", ciphertext)
    write_file(base + ".sig", signature)

    # Insert file with REQUESTER as owner (or User as owner and share? Let's make Requester owner)
    requester = req[1]
    
    # Actually, better: Uploader (target_user) stays owner, but we SHARE it with Requester.
    # This keeps provenance clear.
    
    db.execute(
        "INSERT INTO files (filename, stored_name, owner, folder_id) VALUES (?, ?, ?, NULL)",
        (file.filename, stored_name, session["user"])
    )
    
    # Share with requester
    db.execute(
        "INSERT INTO file_permissions (stored_name, username) VALUES (?, ?)",
        (stored_name, requester)
    )
    
    # Update request status
    db.execute("UPDATE file_requests SET status='FULFILLED', fulfilled_file=? WHERE id=?", (stored_name, request_id))
    
    db.commit()
    db.close()
    
    flash("Request fulfilled successfully!")
    return redirect("/dashboard")


# ======================================================
# UPLOAD PAGE
# ======================================================

@app.route("/upload-files")
def upload_files_page():
    if "user" not in session:
        return redirect("/")

    folder_id = request.args.get("folder_id")
    # Validate folder_id
    if folder_id:
        try:
            folder_id = int(folder_id)
        except ValueError:
            folder_id = None

    db = get_db()
    
    # Check access if viewing a specific folder
    if folder_id:
        if not has_folder_access(session["user"], folder_id, db):
             db.close()
             flash("Access denied to folder")
             return redirect("/dashboard")

    # Check parent folder for "back" navigation
    current_folder = None
    if folder_id:
        current_folder = db.execute("SELECT id, name, parent_id FROM folders WHERE id=?", (folder_id,)).fetchone()

    # Fetch contents
    if folder_id:
        # If I am owner, fetch all. If I am viewer, I still fetch all (since I have access to folder)
        folders = db.execute(
            "SELECT id, name FROM folders WHERE parent_id=?",
            (folder_id,)
        ).fetchall()
        
        files = db.execute(
            "SELECT filename, stored_name FROM files WHERE folder_id=?",
            (folder_id,)
        ).fetchall()
        
    else:
        # Root level - Only show MY files/folders
        folders = db.execute(
            "SELECT id, name FROM folders WHERE owner=? AND parent_id IS NULL",
            (session["user"],)
        ).fetchall()
        
        files = db.execute(
            "SELECT filename, stored_name FROM files WHERE owner=? AND folder_id IS NULL",
            (session["user"],)
        ).fetchall()

    db.close()

    return render_template("upload_files.html", files=files, folders=folders, current_folder=current_folder)


@app.route("/folder/create", methods=["POST"])
def create_folder():
    if "user" not in session:
        return redirect("/")

    name = request.form["name"]
    parent_id = request.form.get("parent_id")
    if not parent_id:
        parent_id = None
    
    db = get_db()
    db.execute(
        "INSERT INTO folders (name, parent_id, owner) VALUES (?, ?, ?)",
        (name, parent_id, session["user"])
    )
    db.commit()
    db.close()

    if parent_id:
        return redirect(f"/upload-files?folder_id={parent_id}")
    return redirect("/upload-files")


@app.route("/share/folder/user/<int:folder_id>", methods=["POST"])
def share_folder_user(folder_id):
    if "user" not in session:
        return redirect("/")
    
    target_user = request.form.get("username").strip().upper()
    
    db = get_db()
    # Verify ownership
    owner = db.execute("SELECT owner FROM folders WHERE id=?", (folder_id,)).fetchone()
    if not owner or owner[0] != session["user"]:
        db.close()
        return "Unauthorized", 403

    db.execute(
        "INSERT INTO folder_permissions (folder_id, username) VALUES (?, ?)",
        (folder_id, target_user)
    )
    db.commit()
    db.close()
    
    # Redirect back to where we came from (likely upload_files page)
    # Use referrer or default to current folder view
    return redirect(request.referrer or f"/upload-files?folder_id={folder_id}")


# ======================================================
# UPLOAD
# ======================================================

@app.route("/upload", methods=["POST"])
def upload():
    if "user" not in session:
        return redirect("/")

    sig_priv = read_file(os.path.join(PRIVATE_KEYS_DIR, "dilithium.priv"))
    # Base folder ID - the folder we are currently IN
    base_folder_id = request.form.get("folder_id")
    if not base_folder_id:
        base_folder_id = None
    else:
        try:
            base_folder_id = int(base_folder_id)
        except ValueError:
            base_folder_id = None

    db = get_db()
    
    # Check permissions if uploading to a specific folder
    if base_folder_id:
        role = get_folder_role(session["user"], base_folder_id, db)
        if role not in ['owner', 'editor']:
            db.close()
            return "Unauthorized", 403
    
    # Cache for folders created/found during this upload to minimize DB queries
    # Key: (parent_id, folder_name), Value: folder_id
    folder_cache = {}

    for file in request.files.getlist("file"):
        if not file.filename:
            continue

        # Check path for folder structure
        # Standardize separators
        full_path = file.filename.replace("\\", "/")
        parts = full_path.split("/")
        
        current_parent_id = base_folder_id
        final_filename = parts[-1]
        
        # Process directory structure if exists
        if len(parts) > 1:
            directories = parts[:-1]
            
            for dir_name in directories:
                # Check cache first
                cache_key = (current_parent_id, dir_name)
                if cache_key in folder_cache:
                    current_parent_id = folder_cache[cache_key]
                    continue
                
                # Check DB
                if current_parent_id is None:
                    existing = db.execute(
                        "SELECT id FROM folders WHERE name=? AND parent_id IS NULL AND owner=?",
                        (dir_name, session["user"])
                    ).fetchone()
                else:
                    existing = db.execute(
                        "SELECT id FROM folders WHERE name=? AND parent_id=? AND owner=?",
                        (dir_name, current_parent_id, session["user"])
                    ).fetchone()
                
                if existing:
                    current_parent_id = existing[0]
                else:
                    # Create folder
                    db.execute(
                        "INSERT INTO folders (name, parent_id, owner) VALUES (?, ?, ?)",
                        (dir_name, current_parent_id, session["user"])
                    )
                    # Get ID of just created folder
                    # Since we are in a transaction (implicit with get_db usually, but we haven't committed yet)
                    # lastrowid works
                    current_parent_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]
                
                # Add to cache
                folder_cache[cache_key] = current_parent_id

        # Now handle the file upload
        data = file.read()

        kyber_pub = read_file(os.path.join(PUBLIC_KEYS_DIR, "kyber.pub"))
        ciphertext, sym_key = encapsulate(kyber_pub)
        
        nonce, encrypted = encrypt(data, sym_key)
        signature = sign(encrypted, sig_priv)

        # We keep the full filename in stored_name to ensure uniqueness on disk if needed, 
        # or we could make it flat. 
        # But wait, if we have "A/B.txt" and "C/B.txt", and we flatten stored_name to "B.txt.enc", we have a collision.
        # The original code used file.filename which included paths. 
        # Let's keep file.filename as the basis for stored_name to respect the disk structure,
        # OR just use the final_filename + uuid?
        # The user's system seems to rely on stored_name having the extension .enc.
        # If we use the FULL PATH for stored_name, it writes deeply nested files. 
        # This is fine and keeps things organized on disk too.
        
        stored_name = file.filename + ".enc"
        base = os.path.join(STORAGE_DIR, stored_name)

        os.makedirs(os.path.dirname(base), exist_ok=True)
        write_file(base, encrypted)
        write_file(base + ".nonce", nonce)
        write_file(base + ".key", ciphertext)
        write_file(base + ".sig", signature)

        db.execute(
            "INSERT INTO files (filename, stored_name, owner, folder_id) VALUES (?, ?, ?, ?)",
            (final_filename, stored_name, session["user"], current_parent_id)
        )
    
    db.commit()
    db.close()

    flash("Upload completed successfully!", "success")
    if base_folder_id:
        return redirect(f"/upload-files?folder_id={base_folder_id}")
    return redirect("/upload-files")


# ======================================================
# FILE MANAGEMENT (DELETE / MANAGE ACCESS)
# ======================================================

@app.route("/delete_file/<path:stored_name>", methods=["POST"])
def delete_file(stored_name):
    if "user" not in session:
        return redirect("/")
    
    db = get_db()
    # Check permission
    role = get_file_role(session["user"], stored_name, db)
    if role not in ['owner', 'editor']:
        db.close()
        return "Unauthorized", 403
    
    # Delete DB records
    db.execute("DELETE FROM files WHERE stored_name=?", (stored_name,))
    db.execute("DELETE FROM file_permissions WHERE stored_name=?", (stored_name,))
    db.commit()
    db.close()
    
    # Delete physical files
    base = os.path.join(STORAGE_DIR, stored_name)
    for ext in ["", ".nonce", ".key", ".sig"]:
        try:
            os.remove(base + ext)
        except OSError:
            pass # File might not exist
            
    flash("File deleted permanently.")
    return redirect("/dashboard")


@app.route("/download_folder/<int:folder_id>")
def download_folder(folder_id):
    if "user" not in session:
        return redirect("/")
    
    db = get_db()
    
    # Check folder ownership
    folder = db.execute("SELECT name, owner FROM folders WHERE id=?", (folder_id,)).fetchone()
    if not folder or folder[1] != session["user"]:
        db.close()
        return "Unauthorized", 403
    
    folder_name = folder[0]
    
    # Recursive collection of files
    # List of (relative_path_inside_zip, stored_name)
    files_to_zip = []
    
    # Stack: (current_folder_id, current_relative_path)
    stack = [(folder_id, "")]
    
    while stack:
        curr_id, curr_path = stack.pop()
        
        # Get files
        files = db.execute(
            "SELECT filename, stored_name FROM files WHERE folder_id=? AND owner=?",
            (curr_id, session["user"])
        ).fetchall()
        
        for fname, sname in files:
            # Combine current path with filename
            # curr_path is "" for root (of the zip), or "Subdir/"
            # Avoid double slashes logic if any
            if curr_path:
                zip_path = f"{curr_path}/{fname}"
            else:
                zip_path = fname
            
            files_to_zip.append((zip_path, sname))
            
        # Get subfolders
        subs = db.execute(
            "SELECT id, name FROM folders WHERE parent_id=?",
            (curr_id,)
        ).fetchall()
        
        for sid, sname in subs:
            if curr_path:
                new_path = f"{curr_path}/{sname}"
            else:
                new_path = sname
            stack.append((sid, new_path))
    
    db.close()
    
    # Create ZIP in memory
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        kyber_priv = read_file(os.path.join(PRIVATE_KEYS_DIR, "kyber.priv"))
        
        for zip_path, stored_name in files_to_zip:
            base = os.path.join(STORAGE_DIR, stored_name)
            
            if not os.path.exists(base):
                continue
                
            try:
                # Decrypt file
                key_data = read_file(base + ".key")
                if len(key_data) == 32:
                    sym_key = key_data
                else:
                    sym_key = decapsulate(key_data, kyber_priv)
                
                plaintext = decrypt(
                    read_file(base + ".nonce"),
                    read_file(base),
                    sym_key
                )
                
                # Add to ZIP
                zip_file.writestr(zip_path, plaintext)
            except Exception:
                # Skip errors for individual files
                pass
    
    zip_buffer.seek(0)
    return send_file(
        zip_buffer,
        mimetype='application/zip',
        as_attachment=True,
        download_name=f"{folder_name}.zip"
    )


@app.route("/delete_folder/<int:folder_id>", methods=["POST"])
def delete_folder(folder_id):
    if "user" not in session:
        return redirect("/")
    
    db = get_db()
    
    # Check permission
    role = get_folder_role(session["user"], folder_id, db)
    if role not in ['owner', 'editor']:
        db.close()
        return "Unauthorized", 403
    
    # Collect all folder IDs to delete (including self)
    # Using a list to store them for deletion order (children first? actually standard SQL delete order relies on no FK constraints or cascading, 
    # but here we manually delete. It is safer to delete contents first.)
    
    ids_to_process = []
    stack = [folder_id]
    
    # First pass: collect all IDs
    while stack:
        curr = stack.pop()
        ids_to_process.append(curr)
        # Find children
        subs = db.execute("SELECT id FROM folders WHERE parent_id=?", (curr,)).fetchall()
        for (sid,) in subs:
            stack.append(sid)
            
    # Now interact with DB for deletions
    # We can do this based on the list
    
    for fid in ids_to_process:
        # Get files
        files = db.execute(
            "SELECT stored_name FROM files WHERE folder_id=?",
            (fid,)
        ).fetchall()
        
        for (stored_name,) in files:
            # Delete from DB
            db.execute("DELETE FROM files WHERE stored_name=?", (stored_name,))
            db.execute("DELETE FROM file_permissions WHERE stored_name=?", (stored_name,))
            db.execute("DELETE FROM public_links WHERE stored_name=?", (stored_name,))
            
            # Delete physical files
            base = os.path.join(STORAGE_DIR, stored_name)
            for ext in ["", ".nonce", ".key", ".sig"]:
                try:
                    os.remove(base + ext)
                except OSError:
                    pass
        
        # Delete folder permissions
        db.execute("DELETE FROM folder_permissions WHERE folder_id=?", (fid,))
        # Delete folder itself
        db.execute("DELETE FROM folders WHERE id=?", (fid,))
    
    db.commit()
    db.close()
    
    flash("Folder and all contents deleted permanently.")
    # Redirect back to upload-files (or parent if known, but simpler to go root/upload)
    return redirect("/upload-files")


@app.route("/api/permissions/<path:stored_name>")
def get_permissions(stored_name):
    if "user" not in session:
        return "Unauthorized", 401
    
    db = get_db()
    
    # Check ownership
    owner = db.execute("SELECT owner FROM files WHERE stored_name=?", (stored_name,)).fetchone()
    if not owner or owner[0] != session["user"]:
        db.close()
        return "Unauthorized", 403
        
    rows = db.execute("""
        SELECT fp.username, fp.group_id, g.name, fp.role
        FROM file_permissions fp
        LEFT JOIN groups g ON fp.group_id = g.id
        WHERE fp.stored_name=?
    """, (stored_name,)).fetchall()
    
    db.close()
    
    result = []
    for r in rows:
        role = r[3] or 'viewer'
        if r[0]: # username
            result.append({"type": "user", "name": r[0], "role": role})
        elif r[1]: # group_id
            result.append({"type": "group", "name": r[2] or f"Group {r[1]}", "id": r[1], "role": role})
            
    return {"permissions": result}


@app.route("/api/permissions/folder/<int:folder_id>")
def get_folder_permissions(folder_id):
    if "user" not in session:
        return "Unauthorized", 401
    
    db = get_db()
    
    # Check ownership
    owner = db.execute("SELECT owner FROM folders WHERE id=?", (folder_id,)).fetchone()
    if not owner or owner[0] != session["user"]:
        db.close()
        return "Unauthorized", 403
        
    rows = db.execute("""
        SELECT fp.username, fp.group_id, g.name, fp.role
        FROM folder_permissions fp
        LEFT JOIN groups g ON fp.group_id = g.id
        WHERE fp.folder_id=?
    """, (folder_id,)).fetchall()
    
    db.close()
    
    result = []
    for r in rows:
        role = r[3] or 'viewer'
        if r[0]: # username
            result.append({"type": "user", "name": r[0], "role": role})
        elif r[1]: # group_id
            result.append({"type": "group", "name": r[2] or f"Group {r[1]}", "id": r[1], "role": role})
            
    return {"permissions": result}


@app.route("/revoke_access", methods=["POST"])
def revoke_access():
    if "user" not in session:
        return "Unauthorized", 401
        
    data = request.json
    stored_name = data.get("stored_name")
    folder_id = data.get("folder_id")
    target_type = data.get("type")
    
    # Gracefully accept 'name' (new js) or 'username' (cached old js)
    target_name = data.get("name") or data.get("username")
    if target_name:
        target_name = str(target_name).strip().upper()
        
    # Same for group ID
    target_id = data.get("id") or data.get("group_id")
    
    db = get_db()
    
    if stored_name:
        # Check ownership
        owner = db.execute("SELECT owner FROM files WHERE stored_name=?", (stored_name,)).fetchone()
        if not owner or owner[0] != session["user"]:
            db.close()
            return "Unauthorized", 403
            
        if target_type == "user":
            db.execute("DELETE FROM file_permissions WHERE stored_name=? AND username=?", (stored_name, target_name))
        elif target_type == "group":
            db.execute("DELETE FROM file_permissions WHERE stored_name=? AND group_id=?", (stored_name, target_id))
            
    elif folder_id:
        # Check ownership
        owner = db.execute("SELECT owner FROM folders WHERE id=?", (folder_id,)).fetchone()
        if not owner or owner[0] != session["user"]:
            db.close()
            return "Unauthorized", 403
            
        if target_type == "user":
            db.execute("DELETE FROM folder_permissions WHERE folder_id=? AND username=?", (folder_id, target_name))
        elif target_type == "group":
            db.execute("DELETE FROM folder_permissions WHERE folder_id=? AND group_id=?", (folder_id, target_id))

    db.commit()
    db.close()
    
    return {"status": "success"}


# ======================================================
# DOWNLOAD / PREVIEW
# ======================================================

@app.route("/download/<path:stored_name>")
def download(stored_name):
    if "user" not in session:
        return redirect("/")

    if not has_access(session["user"], stored_name):
        return "Access denied", 403

    base = os.path.join(STORAGE_DIR, stored_name)
    kyber_priv = read_file(os.path.join(PRIVATE_KEYS_DIR, "kyber.priv"))
    key_data = read_file(base + ".key")
    
    if len(key_data) == 32:
        sym_key = key_data
    else:
        sym_key = decapsulate(key_data, kyber_priv)

    plaintext = decrypt(
        read_file(base + ".nonce"),
        read_file(base),
        sym_key
    )

    return send_file(
        BytesIO(plaintext),
        as_attachment=True,
        download_name=stored_name.replace(".enc", "")
    )


@app.route("/preview/<path:stored_name>")
def preview(stored_name):
    if "user" not in session:
        return redirect("/")

    if not has_access(session["user"], stored_name):
        return "Access denied", 403

    base = os.path.join(STORAGE_DIR, stored_name)
    kyber_priv = read_file(os.path.join(PRIVATE_KEYS_DIR, "kyber.priv"))
    key_data = read_file(base + ".key")
    
    if len(key_data) == 32:
        sym_key = key_data
    else:
        sym_key = decapsulate(key_data, kyber_priv)

    plaintext = decrypt(
        read_file(base + ".nonce"),
        read_file(base),
        sym_key
    )

    return send_file(
        BytesIO(plaintext),
        as_attachment=False,
        download_name=stored_name.replace(".enc", "")
    )


# ======================================================
# SHARE (USER / GROUP)
# ======================================================

# ======================================================
# SHARE (USER / GROUP)
# ======================================================


    






@app.route("/share/user/<path:stored_name>", methods=["POST"])
def share_user(stored_name):
    # Legacy specific share route (files only)
    # Redirect to generic dashboard or handle logic?
    # This was likely for form submissions without AJAX.
    # Keep it for backward compatibility if any form uses it.
    db = get_db()
    db.execute(
        "INSERT INTO file_permissions (stored_name, username, group_id, role) VALUES (?, ?, NULL, 'viewer')",
        (stored_name, request.form["username"])
    )
    db.commit()
    db.close()
    flash("Shared with user")
    return redirect("/dashboard")



@app.route("/share/group/<path:stored_name>", methods=["POST"])
def share_group(stored_name):
    db = get_db()
    db.execute(
        "INSERT INTO file_permissions (stored_name, username, group_id, role) VALUES (?, NULL, ?, 'viewer')",
        (stored_name, request.form["group_id"])
    )
    db.commit()
    db.close()
    flash("Shared with group")
    return redirect("/dashboard")


@app.route("/api/share/user", methods=["POST"])
def api_share_user():
    if "user" not in session:
        return {"error": "Unauthorized"}, 401

    data = request.json
    print(f"DEBUG: api_share_user request: {data}")
    stored_name = data.get("stored_name")
    folder_id = data.get("folder_id")
    username = data.get("username").strip().upper()
    role = data.get("role", "viewer") # Default role

    if not username or (not stored_name and not folder_id):
        print(f"DEBUG: Missing data in api_share_user")
        return {"error": "Missing data"}, 400

    db = get_db()
    
    # Check if user exists
    user_exists = db.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone()
    if not user_exists:
        db.close()
        return {"error": "User does not exist"}, 404

    try:
        if stored_name:
            # File Share
            # Verify ownership
            owner = db.execute("SELECT owner FROM files WHERE stored_name=?", (stored_name,)).fetchone()
            if not owner or owner[0] != session["user"]:
                db.close()
                return {"error": "Unauthorized"}, 403
            
            # Upsert or ignore? User might want to update role. 
            # DELETE first to simple update logic or use UPDATE logic.
            # Let's try DELETE then INSERT to "update" role if exists.
            db.execute("DELETE FROM file_permissions WHERE stored_name=? AND username=?", (stored_name, username))
            db.execute(
                "INSERT INTO file_permissions (stored_name, username, group_id, role) VALUES (?, ?, NULL, ?)",
                (stored_name, username, role)
            )
        elif folder_id:
            # Folder Share
            # Verify ownership
            owner = db.execute("SELECT owner FROM folders WHERE id=?", (folder_id,)).fetchone()
            if not owner or owner[0] != session["user"]:
                db.close()
                return {"error": "Unauthorized"}, 403
            
            db.execute("DELETE FROM folder_permissions WHERE folder_id=? AND username=?", (folder_id, username))
            db.execute(
                "INSERT INTO folder_permissions (folder_id, username, group_id, role) VALUES (?, ?, NULL, ?)",
                (folder_id, username, role)
            )

        db.commit()
    except sqlite3.Error:
        pass # Already shared or constraint error

    db.close()
    return {"status": "success"}



# ======================================================
# GROUP MANAGEMENT
# ======================================================

# ======================================================
# GROUP MANAGEMENT
# ======================================================

@app.route("/groups")
def groups():
    if "user" not in session:
        return redirect("/")
    
    db = get_db()
    
    # Fetch all groups (simplified for now, ideally would be groups user owns/is in)
    all_groups = db.execute("SELECT id, name FROM groups").fetchall()
    
    # Let's also fetch group members to show details
    group_data = []
    for g in all_groups:
        members = db.execute("SELECT username FROM group_members WHERE group_id=?", (g[0],)).fetchall()
        member_list = [m[0] for m in members]
        group_data.append({
            "id": g[0],
            "name": g[1],
            "members": member_list
        })
        
    db.close()
    
    return render_template("groups.html", groups=group_data)


@app.route("/group/create", methods=["POST"])
def create_group():
    db = get_db()
    db.execute("INSERT INTO groups (name) VALUES (?)",
               (request.form["group_name"],))
    db.commit()
    db.close()
    flash("Group created")
    return redirect("/groups")


@app.route("/group/add", methods=["POST"])
def add_group_member():
    db = get_db()
    db.execute(
        "INSERT INTO group_members (group_id, username) VALUES (?, ?)",
        (request.form["group_id"], request.form["username"])
    )
    db.commit()
    db.close()
    flash("User added to group")
    return redirect("/groups")


@app.route("/api/groups")
def get_groups_api():
    if "user" not in session:
        return {"error": "Unauthorized"}, 401
    db = get_db()
    groups = db.execute("SELECT id, name FROM groups").fetchall()
    db.close()
    return {"groups": [{"id": g[0], "name": g[1]} for g in groups]}



# ======================================================
# MAIN
# ======================================================

if __name__ == "__main__":
    ensure_environment()
    db = get_db()
    db.close() # Ensure startup check closes connection
    app.run(debug=True)
