from fastapi import FastAPI, HTTPException
from services.common import connect

app=FastAPI(title="Restaurant & Catalogue Service")

@app.on_event("startup")
def init_db():
    with connect("catalogue.db") as db:
        db.execute("""CREATE TABLE IF NOT EXISTS restaurants(
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, cuisine TEXT, rating REAL, delivery_minutes INTEGER, image TEXT)""")
        db.execute("""CREATE TABLE IF NOT EXISTS foods(
            id INTEGER PRIMARY KEY, restaurant_id INTEGER NOT NULL, name TEXT NOT NULL,
            description TEXT, category TEXT, price REAL NOT NULL, image TEXT, available INTEGER DEFAULT 1)""")
        if db.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0] == 0:
            restaurants=[
                (1,"Spice Route","North Indian",4.5,30,""),
                (2,"Pizza Corner","Italian",4.3,35,""),
                (3,"Green Bowl","Healthy",4.6,25,"")]
            db.executemany("INSERT INTO restaurants VALUES(?,?,?,?,?,?)",restaurants)
            foods=[
                (1,1,"Paneer Butter Masala","Creamy tomato gravy","Main Course",240,"",1),
                (2,1,"Butter Naan","Soft tandoor-baked naan","Breads",45,"",1),
                (3,1,"Veg Biryani","Aromatic rice with vegetables","Rice",190,"",1),
                (4,2,"Margherita Pizza","Classic cheese pizza","Pizza",229,"",1),
                (5,2,"Farmhouse Pizza","Loaded vegetable pizza","Pizza",329,"",1),
                (6,2,"Garlic Bread","Toasted garlic bread","Sides",119,"",1),
                (7,3,"Protein Salad Bowl","Fresh greens and protein","Healthy",199,"",1),
                (8,3,"Fruit Smoothie","Seasonal fruit smoothie","Drinks",129,"",1)]
            db.executemany("INSERT INTO foods VALUES(?,?,?,?,?,?,?,?)",foods)

@app.get("/health")
def health(): return {"service":"catalogue","status":"ok"}

@app.get("/restaurants")
def restaurants(q:str|None=None):
    with connect("catalogue.db") as db:
        if q:
            rows=db.execute("SELECT * FROM restaurants WHERE LOWER(name) LIKE ? OR LOWER(cuisine) LIKE ?",
                            (f"%{q.lower()}%",f"%{q.lower()}%")).fetchall()
        else: rows=db.execute("SELECT * FROM restaurants ORDER BY rating DESC").fetchall()
    return [dict(r) for r in rows]

@app.get("/restaurants/{restaurant_id}")
def restaurant(restaurant_id:int):
    with connect("catalogue.db") as db:
        row=db.execute("SELECT * FROM restaurants WHERE id=?",(restaurant_id,)).fetchone()
    if not row: raise HTTPException(404,"Restaurant not found")
    return dict(row)

@app.get("/foods")
def foods(q:str|None=None, restaurant_id:int|None=None):
    sql="SELECT f.*,r.name AS restaurant_name FROM foods f JOIN restaurants r ON r.id=f.restaurant_id WHERE f.available=1"
    args=[]
    if q: sql+=" AND (LOWER(f.name) LIKE ? OR LOWER(f.category) LIKE ?)"; args += [f"%{q.lower()}%",f"%{q.lower()}%"]
    if restaurant_id: sql+=" AND f.restaurant_id=?"; args.append(restaurant_id)
    with connect("catalogue.db") as db: rows=db.execute(sql,args).fetchall()
    return [dict(r) for r in rows]

@app.get("/foods/{food_id}")
def food(food_id:int):
    with connect("catalogue.db") as db:
        row=db.execute("SELECT * FROM foods WHERE id=? AND available=1",(food_id,)).fetchone()
    if not row: raise HTTPException(404,"Food item not found")
    return dict(row)
