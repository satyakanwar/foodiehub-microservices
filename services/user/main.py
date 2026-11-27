import os, hashlib, hmac, jwt
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from services.common import connect

app = FastAPI(title="User Service")
SECRET = os.getenv("JWT_SECRET", "local-dev-secret-change-me")

class RegisterIn(BaseModel):
    name: str
    email: str
    password: str

class LoginIn(BaseModel):
    email: str
    password: str

def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 180000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password, stored):
    salt_hex, digest_hex = stored.split("$", 1)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 180000)
    return hmac.compare_digest(digest.hex(), digest_hex)

@app.on_event("startup")
def init_db():
    with connect("users.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer')""")

@app.get("/health")
def health(): return {"service":"user","status":"ok"}

@app.post("/register")
def register(data: RegisterIn):
    if len(data.password) < 8:
        raise HTTPException(400, "Password must contain at least 8 characters")
    try:
        with connect("users.db") as db:
            cur = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                             (data.name.strip(), data.email.lower().strip(), hash_password(data.password)))
            return {"id":cur.lastrowid,"name":data.name,"email":data.email.lower(),"role":"customer"}
    except Exception as exc:
        if "UNIQUE" in str(exc): raise HTTPException(409, "Email is already registered")
        raise HTTPException(400, "Could not register user")

@app.post("/login")
def login(data: LoginIn):
    with connect("users.db") as db:
        user = db.execute("SELECT * FROM users WHERE email=?", (data.email.lower().strip(),)).fetchone()
    if not user or not verify_password(data.password, user["password_hash"]):
        raise HTTPException(401, "Invalid email or password")
    token = jwt.encode({"sub":str(user["id"]), "role":user["role"],
                        "exp":datetime.now(timezone.utc)+timedelta(hours=12)}, SECRET, algorithm="HS256")
    return {"access_token":token,"token_type":"bearer",
            "user":{"id":user["id"],"name":user["name"],"email":user["email"],"role":user["role"]}}

@app.get("/users/{user_id}")
def get_user(user_id:int):
    with connect("users.db") as db:
        user=db.execute("SELECT id,name,email,role FROM users WHERE id=?", (user_id,)).fetchone()
    if not user: raise HTTPException(404,"User not found")
    return dict(user)
