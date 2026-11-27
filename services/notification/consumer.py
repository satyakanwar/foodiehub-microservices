import os, json, time, logging, sqlite3
from pathlib import Path
import pika

logging.basicConfig(level=logging.INFO)
log=logging.getLogger("notification")
DATA=Path(os.getenv("DATA_DIR","data")); DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/"notifications.db"

def save(event):
    with sqlite3.connect(DB) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS notifications(
            id INTEGER PRIMARY KEY AUTOINCREMENT,event TEXT,order_id TEXT,user_id INTEGER,
            message TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        msg=f"Your order {event.get('order_id')} has been confirmed."
        db.execute("INSERT INTO notifications(event,order_id,user_id,message) VALUES(?,?,?,?)",
                   (event.get("event"),event.get("order_id"),event.get("user_id"),msg))
    log.info("Notification recorded: %s",msg)

def main():
    url=os.getenv("RABBITMQ_URL","amqp://guest:guest@localhost:5672/")
    while True:
        try:
            connection=pika.BlockingConnection(pika.URLParameters(url))
            channel=connection.channel()
            channel.exchange_declare(exchange="foodiehub.events",exchange_type="fanout",durable=True)
            q=channel.queue_declare(queue="notification.orders",durable=True)
            channel.queue_bind(exchange="foodiehub.events",queue=q.method.queue)
            def callback(ch,method,properties,body):
                try:
                    save(json.loads(body)); ch.basic_ack(delivery_tag=method.delivery_tag)
                except Exception:
                    log.exception("Could not process notification"); ch.basic_nack(delivery_tag=method.delivery_tag,requeue=True)
            log.info("Notification consumer listening for order events")
            channel.basic_qos(prefetch_count=1)
            channel.basic_consume(queue=q.method.queue,on_message_callback=callback)
            channel.start_consuming()
        except Exception as exc:
            log.warning("RabbitMQ unavailable: %s; retrying in 5 seconds",exc)
            time.sleep(5)

if __name__=="__main__": main()
