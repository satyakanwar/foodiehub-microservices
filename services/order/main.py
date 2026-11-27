import os, json, uuid, logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import pika
from services.common import connect

logging.basicConfig(level=logging.INFO)
log=logging.getLogger("order")
app=FastAPI(title="Order Service")
RABBIT=os.getenv("RABBITMQ_URL","amqp://guest:guest@localhost:5672/")

class OrderIn(BaseModel):
    user_id:int
    items:list[dict]
    total:float
    payment_id:str
    address:str

@app.on_event("startup")
def init_db():
    with connect("orders.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS orders(
            id TEXT PRIMARY KEY,user_id INTEGER,items_json TEXT,total REAL,
            payment_id TEXT,status TEXT,address TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")

@app.get("/health")
def health(): return {"service":"order","status":"ok"}

def publish_event(payload):
    try:
        params=pika.URLParameters(RABBIT); params.socket_timeout=2; params.connection_attempts=1
        connection=pika.BlockingConnection(params)
        channel=connection.channel()
        channel.exchange_declare(exchange="foodiehub.events",exchange_type="fanout",durable=True)
        channel.basic_publish(exchange="foodiehub.events",routing_key="",body=json.dumps(payload),
                              properties=pika.BasicProperties(delivery_mode=2))
        connection.close()
    except Exception as exc:
        log.warning("RabbitMQ event not published (order still saved): %s",exc)

@app.post("/orders")
def create_order(data:OrderIn):
    if not data.items: raise HTTPException(400,"Cannot place an empty order")
    order_id="ord_"+uuid.uuid4().hex[:10]
    with connect("orders.db") as db:
        db.execute("INSERT INTO orders(id,user_id,items_json,total,payment_id,status,address) VALUES(?,?,?,?,?,?,?)",
                   (order_id,data.user_id,json.dumps(data.items),data.total,data.payment_id,"CONFIRMED",data.address))
    event={"event":"order.created","order_id":order_id,"user_id":data.user_id,"total":data.total}
    publish_event(event)
    return {"id":order_id,"user_id":data.user_id,"items":data.items,"total":data.total,
            "payment_id":data.payment_id,"status":"CONFIRMED","address":data.address}

@app.get("/orders/{user_id}")
def list_orders(user_id:int):
    with connect("orders.db") as db:
        rows=db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC",(user_id,)).fetchall()
    return [{"id":r["id"],"user_id":r["user_id"],"items":json.loads(r["items_json"]),
             "total":r["total"],"payment_id":r["payment_id"],"status":r["status"],
             "address":r["address"],"created_at":r["created_at"]} for r in rows]
