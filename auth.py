import os, sqlite3, secrets, hashlib, hmac, json, base64, re, smtplib, logging
from pathlib import Path
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from fastapi import APIRouter, HTTPException, Request, Response, Depends, UploadFile, File
from pydantic import BaseModel, Field, field_validator

DB_PATH = Path(os.getenv("MIRA_DB_PATH", str(Path(__file__).resolve().parent / "data" / "mira.db")))
SESSION_DAYS = int(os.getenv("MIRA_SESSION_DAYS", "14"))
COOKIE_SECURE = os.getenv("MIRA_COOKIE_SECURE", "false").lower() == "true"
PASSWORD_ITERATIONS = 310000
router = APIRouter(prefix="/api/auth", tags=["accounts"])

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH); c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("""CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE COLLATE NOCASE,
      password_hash TEXT NOT NULL, display_name TEXT NOT NULL, avatar_path TEXT DEFAULT '',
      created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS user_sessions(
      id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      token_hash TEXT NOT NULL UNIQUE, device TEXT DEFAULT '', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
      expires_at TEXT NOT NULL, last_seen TEXT DEFAULT CURRENT_TIMESTAMP)""")
    c.execute("""CREATE TABLE IF NOT EXISTS user_conversations(
      id TEXT NOT NULL, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      title TEXT NOT NULL DEFAULT 'New conversation', messages_json TEXT NOT NULL DEFAULT '[]',
      updated_at TEXT NOT NULL, PRIMARY KEY(id,user_id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS password_reset_tokens(
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
      token_hash TEXT NOT NULL UNIQUE,
      expires_at TEXT NOT NULL,
      created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
    c.commit()
    return c

def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return "pbkdf2_sha256$%d$%s$%s" % (PASSWORD_ITERATIONS, base64.urlsafe_b64encode(salt).decode(), base64.urlsafe_b64encode(digest).decode())

def verify_password(password, stored):
    try:
        scheme, iters, salt, digest = stored.split("$")
        if scheme != "pbkdf2_sha256": return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.urlsafe_b64decode(salt), int(iters))
        return hmac.compare_digest(actual, base64.urlsafe_b64decode(digest))
    except Exception: return False

class Register(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value): raise ValueError("Enter a valid email address.")
        return value
    @field_validator("password")
    @classmethod
    def strong_password(cls, value):
        if not any(x.isalpha() for x in value) or not any(x.isdigit() for x in value):
            raise ValueError("Password must include letters and numbers.")
        return value

class Login(BaseModel):
    email: str
    password: str

def current_user(request: Request):
    token = request.cookies.get("mira_session", "")
    if not token: raise HTTPException(401, "Please sign in.")
    c = connect()
    try:
        row = c.execute("""SELECT u.id,u.email,u.display_name,u.avatar_path,s.id session_id
          FROM user_sessions s JOIN users u ON u.id=s.user_id
          WHERE s.token_hash=? AND s.expires_at>?""",
          (hashlib.sha256(token.encode()).hexdigest(), datetime.now(timezone.utc).isoformat())).fetchone()
        if not row: raise HTTPException(401, "Session expired. Please sign in again.")
        c.execute("UPDATE user_sessions SET last_seen=? WHERE id=?", (datetime.now(timezone.utc).isoformat(), row["session_id"]))
        c.commit()
        return dict(row)
    finally: c.close()

def set_session(response, user_id, device=""):
    token = secrets.token_urlsafe(48)
    expiry = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).isoformat()
    c = connect()
    try:
        c.execute("INSERT INTO user_sessions(user_id,token_hash,device,expires_at) VALUES(?,?,?,?)",
                  (user_id, hashlib.sha256(token.encode()).hexdigest(), device[:160], expiry)); c.commit()
    finally: c.close()
    response.set_cookie("mira_session", token, max_age=SESSION_DAYS*86400, httponly=True, secure=COOKIE_SECURE, samesite="lax", path="/")
    response.set_cookie("mira_csrf", secrets.token_urlsafe(32), max_age=SESSION_DAYS*86400, httponly=False, secure=COOKIE_SECURE, samesite="lax", path="/")

@router.post("/register")
def register(payload: Register, request: Request, response: Response):
    c = connect()
    try:
        cur = c.execute("INSERT INTO users(email,password_hash,display_name) VALUES(?,?,?)",
                        (payload.email, hash_password(payload.password), payload.display_name.strip()))
        c.commit(); user_id = cur.lastrowid
    except sqlite3.IntegrityError: raise HTTPException(409, "An account with this email already exists.")
    finally: c.close()
    set_session(response, user_id, request.headers.get("user-agent", ""))
    return {"authenticated": True, "user": {"id": user_id, "email": payload.email, "display_name": payload.display_name.strip()}}

@router.post("/login")
def login(payload: Login, request: Request, response: Response):
    c = connect()
    try: row = c.execute("SELECT id,password_hash,email,display_name FROM users WHERE email=? COLLATE NOCASE", (payload.email.strip(),)).fetchone()
    finally: c.close()
    if not row or not verify_password(payload.password, row["password_hash"]): raise HTTPException(401, "Email or password is incorrect.")
    set_session(response, row["id"], request.headers.get("user-agent", ""))
    return {"authenticated": True, "user": {"id": row["id"], "email": row["email"], "display_name": row["display_name"]}}

@router.get("/me")
def me(user=Depends(current_user)):
    return {"user": {k: user[k] for k in ("id", "email", "display_name", "avatar_path")}}

@router.patch("/profile")
def update_profile(payload: dict, user=Depends(current_user)):
    name = payload.get("display_name")
    if not isinstance(name, str) or not name.strip() or len(name) > 80: raise HTTPException(400, "Display name must be 1–80 characters.")
    c = connect()
    try: c.execute("UPDATE users SET display_name=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", (name.strip(), user["id"])); c.commit()
    finally: c.close()
    return {"display_name": name.strip()}

@router.post("/avatar")
async def avatar(file: UploadFile = File(...), user=Depends(current_user)):
    raw = await file.read(2*1024*1024+1)
    if len(raw) > 2*1024*1024: raise HTTPException(413, "Profile image must be 2 MB or smaller.")
    signatures = {"image/jpeg": b"\xff\xd8\xff", "image/png": b"\x89PNG\r\n\x1a\n", "image/webp": b"RIFF"}
    mime = file.content_type or ""
    if mime not in signatures or not raw.startswith(signatures[mime]): raise HTTPException(400, "Use a valid JPG, PNG or WEBP image.")
    if mime == "image/webp" and raw[8:12] != b"WEBP": raise HTTPException(400, "Invalid WEBP image.")
    ext = {"image/jpeg":"jpg", "image/png":"png", "image/webp":"webp"}[mime]
    folder = DB_PATH.parent / "avatars"; folder.mkdir(parents=True, exist_ok=True)
    name = "user-%s.%s" % (user["id"], ext); (folder/name).write_bytes(raw)
    c = connect()
    try: c.execute("UPDATE users SET avatar_path=? WHERE id=?", ("/api/auth/avatar/"+name, user["id"])); c.commit()
    finally: c.close()
    return {"avatar_path": "/api/auth/avatar/"+name}

@router.get("/avatar/{filename}")
def get_avatar(filename: str, user=Depends(current_user)):
    if filename not in {"user-%s.jpg"%user["id"], "user-%s.png"%user["id"], "user-%s.webp"%user["id"]}: raise HTTPException(404, "Image not found.")
    path = DB_PATH.parent / "avatars" / filename
    if not path.is_file(): raise HTTPException(404, "Image not found.")
    from fastapi.responses import FileResponse
    return FileResponse(path)

@router.get("/sessions")
def sessions(user=Depends(current_user)):
    c = connect()
    try: rows = c.execute("SELECT id,device,created_at,last_seen,expires_at FROM user_sessions WHERE user_id=? ORDER BY id DESC", (user["id"],)).fetchall()
    finally: c.close()
    return [dict(x) for x in rows]

@router.delete("/sessions/{session_id}")
def revoke_session(session_id: int, user=Depends(current_user)):
    c = connect()
    try: c.execute("DELETE FROM user_sessions WHERE id=? AND user_id=?", (session_id, user["id"])); c.commit()
    finally: c.close()
    return {"revoked": True}

@router.post("/logout")
def logout(request: Request, response: Response, user=Depends(current_user)):
    c = connect()
    try: c.execute("DELETE FROM user_sessions WHERE token_hash=?", (hashlib.sha256(request.cookies.get("mira_session","").encode()).hexdigest(),)); c.commit()
    finally: c.close()
    response.delete_cookie("mira_session", path="/"); response.delete_cookie("mira_csrf", path="/")
    return {"logged_out": True}

@router.get("/export")
def export_account(user=Depends(current_user)):
    c = connect()
    try:
        rows = c.execute("SELECT id,title,messages_json,updated_at FROM user_conversations WHERE user_id=? ORDER BY updated_at DESC", (user["id"],)).fetchall()
        return {"version":1,"account":{"email":user["email"],"display_name":user["display_name"]},"conversations":[dict(x) for x in rows]}
    finally: c.close()

@router.delete("/account")
def delete_account(payload: dict, response: Response, user=Depends(current_user)):
    c = connect()
    try:
        row = c.execute("SELECT password_hash FROM users WHERE id=?", (user["id"],)).fetchone()
        if not row or not verify_password(payload.get("password",""), row["password_hash"]): raise HTTPException(401, "Enter your current password to delete the account.")
        c.execute("DELETE FROM users WHERE id=?", (user["id"],)); c.commit()
    finally: c.close()
    response.delete_cookie("mira_session", path="/"); response.delete_cookie("mira_csrf", path="/")
    return {"deleted": True}

@router.get("/conversations")
def list_conversations(user=Depends(current_user)):
    c = connect()
    try: rows = c.execute("SELECT id,title,messages_json,updated_at FROM user_conversations WHERE user_id=? ORDER BY updated_at DESC", (user["id"],)).fetchall()
    finally: c.close()
    return [dict(x) for x in rows]

@router.put("/conversations/{conversation_id}")
def save_conversation(conversation_id: str, payload: dict, user=Depends(current_user)):
    title = payload.get("title","Conversation"); messages = payload.get("messages",[])
    if len(conversation_id)>100 or not isinstance(title,str) or len(title)>100 or not isinstance(messages,list) or len(messages)>100: raise HTTPException(400, "Invalid conversation data.")
    if any(not isinstance(m,dict) or m.get("role") not in ("user","assistant") or not isinstance(m.get("content"),str) or len(m["content"])>12000 for m in messages): raise HTTPException(400, "Invalid message format.")
    c = connect()
    try:
        c.execute("""INSERT INTO user_conversations(id,user_id,title,messages_json,updated_at) VALUES(?,?,?,?,?)
          ON CONFLICT(id,user_id) DO UPDATE SET title=excluded.title,messages_json=excluded.messages_json,updated_at=excluded.updated_at""",
          (conversation_id,user["id"],title,json.dumps(messages[-100:],ensure_ascii=False),datetime.now(timezone.utc).isoformat())); c.commit()
    finally: c.close()
    return {"saved": True}

@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str, user=Depends(current_user)):
    c = connect()
    try: cur = c.execute("DELETE FROM user_conversations WHERE id=? AND user_id=?", (conversation_id,user["id"])); c.commit()
    finally: c.close()
    return {"deleted": bool(cur.rowcount)}

@router.post("/password/change")
def change_password(payload: dict, user=Depends(current_user)):
    old = payload.get("current_password",""); new = payload.get("new_password","")
    if not isinstance(new,str) or len(new)<12 or len(new)>128 or not any(x.isalpha() for x in new) or not any(x.isdigit() for x in new): raise HTTPException(400, "New password must be 12–128 characters and include letters and numbers.")
    c = connect()
    try:
        row = c.execute("SELECT password_hash FROM users WHERE id=?", (user["id"],)).fetchone()
        if not verify_password(old,row["password_hash"]): raise HTTPException(401, "Current password is incorrect.")
        c.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(new),user["id"]))
        c.execute("DELETE FROM user_sessions WHERE user_id=? AND id<>?", (user["id"],user["session_id"])); c.commit()
    finally: c.close()
    return {"changed": True, "other_sessions_revoked": True}

class ForgotPassword(BaseModel):
    email: str = Field(min_length=5, max_length=254)

class ResetPassword(BaseModel):
    token: str = Field(min_length=32, max_length=200)
    new_password: str = Field(min_length=12, max_length=128)
    @field_validator("new_password")
    @classmethod
    def strong_reset_password(cls, value):
        if not any(x.isalpha() for x in value) or not any(x.isdigit() for x in value):
            raise ValueError("Password must include letters and numbers.")
        return value


def _send_password_reset_email(recipient: str, token: str):
    host = os.getenv("MIRA_SMTP_HOST", "").strip()
    sender = os.getenv("MIRA_SMTP_FROM", "").strip()
    base_url = os.getenv("MIRA_PUBLIC_BASE_URL", "").strip().rstrip("/")
    if not host or not sender or not base_url:
        raise RuntimeError("Password recovery mail settings are incomplete.")
    port = int(os.getenv("MIRA_SMTP_PORT", "587"))
    username = os.getenv("MIRA_SMTP_USERNAME", "")
    password = os.getenv("MIRA_SMTP_PASSWORD", "")
    use_ssl = os.getenv("MIRA_SMTP_SSL", "false").lower() == "true"
    use_starttls = os.getenv("MIRA_SMTP_STARTTLS", "true").lower() == "true"
    link = base_url + "/reset-password?token=" + token
    message = EmailMessage()
    message["Subject"] = "Reset your Mira AI password"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(
        "A password reset was requested for your Mira AI account.\n\n"
        "Open this one-time link within 30 minutes:\n" + link +
        "\n\nIf you did not request this, you can ignore this email."
    )
    timeout = float(os.getenv("MIRA_SMTP_TIMEOUT", "10"))
    if use_ssl:
        with smtplib.SMTP_SSL(host, port, timeout=timeout) as smtp:
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    else:
        with smtplib.SMTP(host, port, timeout=timeout) as smtp:
            smtp.ehlo()
            if use_starttls:
                smtp.starttls()
                smtp.ehlo()
            if username:
                smtp.login(username, password)
            smtp.send_message(message)


@router.post("/password/forgot")
def forgot_password(payload: ForgotPassword):
    email = payload.email.strip().lower()
    # Validate provider configuration before account lookup to avoid account enumeration.
    if not os.getenv("MIRA_SMTP_HOST", "").strip() or not os.getenv("MIRA_SMTP_FROM", "").strip() or not os.getenv("MIRA_PUBLIC_BASE_URL", "").strip():
        raise HTTPException(503, "Password recovery email is not configured on this Mira server.")
    c = connect()
    raw_token = secrets.token_urlsafe(48)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    try:
        c.execute("DELETE FROM password_reset_tokens WHERE expires_at<=?", (datetime.now(timezone.utc).isoformat(),))
        row = c.execute("SELECT id FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()
        if row:
            c.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (row["id"],))
            expiry = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
            c.execute("INSERT INTO password_reset_tokens(user_id,token_hash,expires_at) VALUES(?,?,?)",
                      (row["id"], token_hash, expiry))
        c.commit()
    finally:
        c.close()
    if row:
        try:
            _send_password_reset_email(email, raw_token)
        except Exception:
            # Never log the reset token or recipient. The response remains generic
            # so callers cannot determine whether an account exists.
            logging.getLogger("mira.auth").exception("Password reset email delivery failed.")
            c = connect()
            try:
                c.execute("DELETE FROM password_reset_tokens WHERE token_hash=?", (token_hash,))
                c.commit()
            finally:
                c.close()
    return {"message": "If an account exists for that email, password reset instructions will be sent."}


@router.post("/password/reset")
def reset_password(payload: ResetPassword):
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    now = datetime.now(timezone.utc).isoformat()
    c = connect()
    try:
        c.execute("BEGIN IMMEDIATE")
        row = c.execute("""SELECT user_id FROM password_reset_tokens
          WHERE token_hash=? AND expires_at>?""", (token_hash, now)).fetchone()
        if not row:
            c.rollback()
            raise HTTPException(400, "This password reset link is invalid or expired. Request a new one.")
        user_id = row["user_id"]
        c.execute("UPDATE users SET password_hash=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                  (hash_password(payload.new_password), user_id))
        c.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (user_id,))
        c.execute("DELETE FROM user_sessions WHERE user_id=?", (user_id,))
        c.commit()
    finally:
        c.close()
    return {"password_reset": True, "sessions_revoked": True}
