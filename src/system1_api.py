"""System 1 API - Backend Order Management System.

This mock API represents the backend system that:
- Receives orders from the frontend
- Manages customer orders and inventory
- Provides order confirmation and tracking
"""

import uuid
from datetime import datetime
from typing import Dict, List
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from src.models import OrderRequest, OrderConfirmation, InventoryUpdate, InventorySyncResponse

app = FastAPI(
    title="System 1 - Backend Order Management API",
    description="Mock API for the backend system that manages customer orders",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orders_db: Dict[str, OrderConfirmation] = {}
inventory_db: Dict[str, int] = {
    "WIDGET-001": 100,
    "GADGET-042": 75,
    "DEVICE-123": 50,
    "TOOL-999": 200,
}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "System 1 API", "timestamp": datetime.now()}


@app.post("/api/orders", response_model=OrderConfirmation)
async def receive_order(order_request: OrderRequest):
    """
    Receive and confirm a new order from the frontend.
    
    This endpoint simulates the backend receiving an order from the customer frontend,
    validating it, and storing it in the order management system.
    """
    if order_request.order_id in orders_db:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Order {order_request.order_id} already exists"
        )
    
    confirmation_id = f"SYS1-{uuid.uuid4().hex[:8].upper()}"
    
    confirmation = OrderConfirmation(
        confirmation_id=confirmation_id,
        order_id=order_request.order_id,
        customer_id=order_request.customer_id,
        items=order_request.items,
        total_amount=order_request.total_amount,
        status="confirmed",
        timestamp=datetime.now()
    )
    
    orders_db[order_request.order_id] = confirmation
    
    return confirmation


@app.get("/api/orders/{order_id}", response_model=OrderConfirmation)
async def get_order(order_id: str):
    """Retrieve order details by order ID."""
    if order_id not in orders_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found"
        )
    
    return orders_db[order_id]


@app.get("/api/inventory")
async def get_inventory():
    """Get current inventory levels."""
    return {
        "inventory": inventory_db,
        "total_skus": len(inventory_db),
        "last_updated": datetime.now()
    }


@app.put("/api/inventory/sync", response_model=InventorySyncResponse)
async def sync_inventory(updates: List[InventoryUpdate]):
    """
    Synchronize inventory levels from System 2.
    
    This endpoint receives inventory updates from System 2 and applies them
    to System 1's inventory database to keep both systems in sync.
    """
    sync_id = f"SYNC-{uuid.uuid4().hex[:8].upper()}"
    updated_count = 0
    
    for update in updates:
        if update.sku in inventory_db:
            inventory_db[update.sku] = update.new_quantity
            updated_count += 1
    
    sync_response = InventorySyncResponse(
        sync_id=sync_id,
        system1_confirmation_id="",
        system2_order_id="",
        updates=updates,
        sync_status="completed",
        items_updated_count=updated_count,
        timestamp=datetime.now()
    )
    
    return sync_response


@app.get("/api/orders")
async def list_orders():
    """List all orders (for debugging/monitoring)."""
    return {
        "orders": list(orders_db.values()),
        "total_orders": len(orders_db)
    }


if __name__ == "__main__":
    print("🚀 Starting System 1 API (Backend Order Management)")
    print("📍 Server: http://localhost:8001")
    print("📖 Docs: http://localhost:8001/docs")
    
    uvicorn.run(
        "system1_api:app",
        host="localhost",
        port=8001,
        reload=True,
        log_level="info"
    )