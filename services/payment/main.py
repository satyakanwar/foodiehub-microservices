import uuid
from fastapi import FastAPI
from pydantic import BaseModel, Field
from services.common import connect

app=FastAPI(title="Payment Service")
class PaymentIn(BaseModel):
    user_id:int
    amount:float=Field(gt=0)
    method:str

@app.on_event("startup")
def init_db():
    with connect("payments.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS payments(
            id TEXT PRIMARY KEY,user_id INTEGER,amount REAL,method TEXT,status TEXT)""")

@app.get("/health")
def health(): return {"service":"payment","status":"ok"}

@app.post("/payments")
def pay(data:PaymentIn):
    payment_id="pay_"+uuid.uuid4().hex[:12]
    # Educational simulation only: no real payment is taken.
    with connect("payments.db") as db:
        db.execute("INSERT INTO payments VALUES(?,?,?,?,?)",
                   (payment_id,data.user_id,data.amount,data.method,"SUCCESS"))
    return {"payment_id":payment_id,"status":"SUCCESS","amount":data.amount,"method":data.method}

@app.get("/payments/{user_id}")
def history(user_id:int):
    with connect("payments.db") as db:
        rows=db.execute("SELECT * FROM payments WHERE user_id=? ORDER BY rowid DESC",(user_id,)).fetchall()
    return [dict(r) for r in rows]
