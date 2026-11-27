from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from services.common import connect

app=FastAPI(title="Cart Service")
class AddItem(BaseModel):
    food_id:int
    name:str
    price:float=Field(gt=0)
    quantity:int=Field(default=1,ge=1,le=20)
    restaurant_id:int

@app.on_event("startup")
def init_db():
    with connect("cart.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS cart_items(
            id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER,food_id INTEGER,name TEXT,
            price REAL,quantity INTEGER,restaurant_id INTEGER,
            UNIQUE(user_id,food_id))""")

@app.get("/health")
def health(): return {"service":"cart","status":"ok"}

@app.get("/{user_id}")
def get_cart(user_id:int):
    with connect("cart.db") as db:
        rows=db.execute("SELECT * FROM cart_items WHERE user_id=? ORDER BY id",(user_id,)).fetchall()
    items=[dict(r) for r in rows]
    return {"items":items,"total":round(sum(x["price"]*x["quantity"] for x in items),2)}

@app.post("/{user_id}/items")
def add_item(user_id:int,item:AddItem):
    with connect("cart.db") as db:
        existing=db.execute("SELECT * FROM cart_items WHERE user_id=? AND food_id=?",(user_id,item.food_id)).fetchone()
        if existing:
            db.execute("UPDATE cart_items SET quantity=MIN(quantity+?,20) WHERE id=?",(item.quantity,existing["id"]))
        else:
            db.execute("INSERT INTO cart_items(user_id,food_id,name,price,quantity,restaurant_id) VALUES(?,?,?,?,?,?)",
                       (user_id,item.food_id,item.name,item.price,item.quantity,item.restaurant_id))
    return get_cart(user_id)

@app.patch("/{user_id}/items/{food_id}")
def update_item(user_id:int,food_id:int,quantity:int):
    if quantity<1 or quantity>20: raise HTTPException(400,"Quantity must be between 1 and 20")
    with connect("cart.db") as db:
        cur=db.execute("UPDATE cart_items SET quantity=? WHERE user_id=? AND food_id=?",(quantity,user_id,food_id))
        if cur.rowcount==0: raise HTTPException(404,"Cart item not found")
    return get_cart(user_id)

@app.delete("/{user_id}/items/{food_id}")
def remove_item(user_id:int,food_id:int):
    with connect("cart.db") as db: db.execute("DELETE FROM cart_items WHERE user_id=? AND food_id=?",(user_id,food_id))
    return get_cart(user_id)

@app.delete("/{user_id}")
def clear_cart(user_id:int):
    with connect("cart.db") as db: db.execute("DELETE FROM cart_items WHERE user_id=?",(user_id,))
    return {"message":"Cart cleared"}
