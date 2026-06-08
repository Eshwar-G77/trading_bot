import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional
from dotenv import load_dotenv

from bot.client import BinanceClient, BinanceClientError
from bot.orders import place_order

# Load environment variables
load_dotenv()

app = FastAPI(title="Trading Bot UI")

# Mount static files and templates
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize Binance Client
def get_client() -> BinanceClient:
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")
    base_url = os.getenv("BINANCE_API_BASE_URL")
    
    if not api_key or not api_secret:
        raise HTTPException(status_code=500, detail="API Key or Secret missing from .env")
        
    return BinanceClient(api_key=api_key, api_secret=api_secret, base_url=base_url)

class OrderRequest(BaseModel):
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: Optional[str] = "GTC"

@app.get("/")
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/status")
async def get_status():
    try:
        client = get_client()
        client.ping()
        client.sync_time()
        account_info = client.get_account_info()
        
        # Find USDT balance
        balance = "0.00"
        for asset in account_info.get("assets", []):
            if asset.get("asset") == "USDT":
                balance = asset.get("walletBalance", "0.00")
                break
                
        return {"status": "ok", "balance": balance}
    except BinanceClientError as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/order")
async def create_order(order: OrderRequest):
    try:
        client = get_client()
        result = place_order(
            client=client,
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            stop_price=order.stop_price,
            time_in_force=order.time_in_force
        )
        
        if result is None:
            raise HTTPException(status_code=400, detail="Order failed. Check the server logs for details.")
            
        return {"status": "success", "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
