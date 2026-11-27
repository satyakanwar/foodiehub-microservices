import os, jwt, httpx
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app=FastAPI(title="FoodieHub API Gateway", description="Frontend entry point for FoodieHub microservices")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173"],allow_credentials=True,
                   allow_methods=["*"],allow_headers=["*"])
SECRET=os.getenv("JWT_SECRET","local-dev-secret-change-me")
# URLS={
#  "user":os.getenv("USER_URL","http://localhost:8001"),
#  "catalogue":os.getenv("CATALOGUE_URL","http://localhost:8002"),
#  "cart":os.getenv("CART_URL","http://localhost:8003"),
#  "order":os.getenv("ORDER_URL","http://localhost:8004"),
#  "payment":os.getenv("PAYMENT_URL","http://localhost:8005")}


URLS={
 "user":os.getenv("USER_URL","http://localhost:8001"),
 "catalogue":os.getenv("CATALOGUE_URL","http://localhost:8002"),
 "cart":os.getenv("CART_URL","http://localhost:8003"),
 "order":os.getenv("ORDER_URL","http://localhost:8004"),
 "payment":os.getenv("PAYMENT_URL","http://localhost:8005"),
 "notification":os.getenv("NOTIFICATION_URL","http://localhost:8006")
}

class RegisterIn(BaseModel):
    name:str; email:str; password:str
class LoginIn(BaseModel):
    email:str; password:str
class CheckoutIn(BaseModel):
    address:str
    payment_method:str="UPI"

async def request(service,path,method="GET",**kwargs):
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            response=await client.request(method,URLS[service]+path,**kwargs)
        if response.status_code>=400:
            try: detail=response.json().get("detail","Service request failed")
            except Exception: detail="Service request failed"
            raise HTTPException(response.status_code,detail)
        return response.json()
    except httpx.RequestError:
        raise HTTPException(503,f"{service.title()} service is temporarily unavailable")

def current_user(authorization:str|None=Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401,"Please log in")
    try:
        payload=jwt.decode(authorization.split(" ",1)[1],SECRET,algorithms=["HS256"])
        return {"id":int(payload["sub"]),"role":payload.get("role","customer")}
    except Exception: raise HTTPException(401,"Invalid or expired token")

@app.get("/health")
def health(): return {"service":"gateway","status":"ok"}

@app.post("/api/auth/register")
async def register(data:RegisterIn): return await request("user","/register","POST",json=data.model_dump())

@app.post("/api/auth/login")
async def login(data:LoginIn): return await request("user","/login","POST",json=data.model_dump())

@app.get("/api/restaurants")
async def restaurants(q:str|None=None): return await request("catalogue","/restaurants",params={"q":q} if q else {})

@app.get("/api/restaurants/{restaurant_id}")
async def restaurant(restaurant_id:int): return await request("catalogue",f"/restaurants/{restaurant_id}")

@app.get("/api/foods")
async def foods(q:str|None=None,restaurant_id:int|None=None):
    params={}
    if q: params["q"]=q
    if restaurant_id: params["restaurant_id"]=restaurant_id
    return await request("catalogue","/foods",params=params)

@app.get("/api/cart")
async def cart(user=Depends(current_user)): return await request("cart",f"/{user['id']}")

@app.post("/api/cart/items")
async def add_cart_item(item:dict,user=Depends(current_user)):
    return await request("cart",f"/{user['id']}/items","POST",json=item)

@app.patch("/api/cart/items/{food_id}")
async def update_cart_item(food_id:int,quantity:int,user=Depends(current_user)):
    return await request("cart",f"/{user['id']}/items/{food_id}","PATCH",params={"quantity":quantity})

@app.delete("/api/cart/items/{food_id}")
async def remove_cart_item(food_id:int,user=Depends(current_user)):
    return await request("cart",f"/{user['id']}/items/{food_id}","DELETE")

@app.post("/api/checkout")
async def checkout(data:CheckoutIn,user=Depends(current_user)):
    cart=await request("cart",f"/{user['id']}")
    if not cart["items"]: raise HTTPException(400,"Your cart is empty")
    payment=await request("payment","/payments","POST",json={
        "user_id":user["id"],"amount":cart["total"],"method":data.payment_method})
    try:
        order=await request("order","/orders","POST",json={
            "user_id":user["id"],"items":cart["items"],"total":cart["total"],
            "payment_id":payment["payment_id"],"address":data.address})
    except Exception:
        # Production implementation must perform a durable refund/compensation here.
        raise
    await request("cart",f"/{user['id']}","DELETE")
    return {"order":order,"payment":payment}

@app.get("/api/orders")
async def orders(user=Depends(current_user)): return await request("order",f"/orders/{user['id']}")

@app.get("/api/payments")
async def payments(user=Depends(current_user)): return await request("payment",f"/payments/{user['id']}")

@app.get("/api/notifications")
async def notifications(user=Depends(current_user)):
    return await request(
        "notification",
        f"/notifications/{user['id']}"
    )


@app.patch("/api/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    user=Depends(current_user)
):
    return await request(
        "notification",
        f"/notifications/{user['id']}/{notification_id}/read",
        "PATCH"
    )


@app.patch("/api/notifications/read-all")
async def mark_all_notifications_read(user=Depends(current_user)):
    return await request(
        "notification",
        f"/notifications/{user['id']}/read-all",
        "PATCH"
    )
