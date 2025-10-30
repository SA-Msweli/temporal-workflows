"""System 2 API - Inventory Management System.

This mock API represents the inventory system that:
- Manages stock levels and availability
- Processes order requests with stock checking
- Reserves inventory for confirmed orders
- Provides stock level updates
"""

import uuid
from datetime import datetime
from typing import Dict, List
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from src.models import OrderConfirmation, StockItem, System2OrderResponse

app = FastAPI(
    title="System 2 - Inventory Management API",
    description="Mock API for the inventory system that manages stock and fulfillment",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

inventory_db: Dict[str, int] = {
    "WIDGET-001": 100,
    "GADGET-042": 75,
    "DEVICE-123": 50,
    "TOOL-999": 200,
}

system2_orders: Dict[str, System2OrderResponse] = {}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "System 2 API", "timestamp": datetime.now()}


@app.get("/api/inventory/check/{sku}")
async def check_stock(sku: str):
    """Check stock availability for a specific SKU."""
    if sku not in inventory_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"SKU {sku} not found in inventory"
        )
    
    return {
        "sku": sku,
        "available_quantity": inventory_db[sku],
        "status": "available" if inventory_db[sku] > 0 else "out_of_stock",
        "last_updated": datetime.now()
    }


@app.get("/api/inventory")
async def get_full_inventory():
    """Get complete inventory status."""
    inventory_status = []
    for sku, quantity in inventory_db.items():
        inventory_status.append({
            "sku": sku,
            "available_quantity": quantity,
            "status": "available" if quantity > 0 else "out_of_stock"
        })
    
    return {
        "inventory": inventory_status,
        "total_skus": len(inventory_db),
        "last_updated": datetime.now()
    }


@app.post("/api/orders/place", response_model=System2OrderResponse)
async def place_order(order_confirmation: OrderConfirmation):
    """
    Process an order by checking stock and reserving inventory.
    
    This endpoint simulates System 2 receiving an order from System 1,
    checking stock availability, and reserving the required inventory.
    """
    system2_order_id = f"SYS2-{uuid.uuid4().hex[:8].upper()}"
    
    stock_reservations: List[StockItem] = []
    total_reserved_value = 0.0
    
    for item in order_confirmation.items:
        sku = item.sku
        requested_qty = item.quantity
        
        if sku not in inventory_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"SKU {sku} not found in inventory system"
            )
        
        available_qty = inventory_db[sku]
        
        if available_qty < requested_qty:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Insufficient stock for SKU {sku}. Available: {available_qty}, Requested: {requested_qty}"
            )
        
        reserved_qty = requested_qty
        remaining_qty = available_qty - reserved_qty
        inventory_db[sku] = remaining_qty
        
        if remaining_qty == 0:
            stock_status = "out_of_stock"
        elif remaining_qty < 10:
            stock_status = "low_stock"
        else:
            stock_status = "available"
        
        stock_item = StockItem(
            sku=sku,
            requested_quantity=requested_qty,
            available_quantity=available_qty,
            reserved_quantity=reserved_qty,
            remaining_quantity=remaining_qty,
            status=stock_status
        )
        
        stock_reservations.append(stock_item)
        total_reserved_value += reserved_qty * item.price
    
    order_response = System2OrderResponse(
        system2_order_id=system2_order_id,
        original_confirmation_id=order_confirmation.confirmation_id,
        stock_reservations=stock_reservations,
        order_status="confirmed",
        total_reserved_value=total_reserved_value,
        timestamp=datetime.now()
    )
    
    system2_orders[system2_order_id] = order_response
    
    return order_response


@app.get("/api/orders/{system2_order_id}", response_model=System2OrderResponse)
async def get_order(system2_order_id: str):
    """Retrieve order details by System 2 order ID."""
    if system2_order_id not in system2_orders:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {system2_order_id} not found"
        )
    
    return system2_orders[system2_order_id]


@app.get("/api/orders")
async def list_orders():
    """List all System 2 orders (for debugging/monitoring)."""
    return {
        "orders": list(system2_orders.values()),
        "total_orders": len(system2_orders)
    }


@app.post("/api/inventory/adjust")
async def adjust_inventory(adjustments: Dict[str, int]):
    """
    Manually adjust inventory levels (for testing/admin purposes).
    
    Example: {"WIDGET-001": 50, "GADGET-042": 25}
    """
    updated_items = []
    
    for sku, new_quantity in adjustments.items():
        if sku in inventory_db:
            old_quantity = inventory_db[sku]
            inventory_db[sku] = new_quantity
            updated_items.append({
                "sku": sku,
                "old_quantity": old_quantity,
                "new_quantity": new_quantity
            })
    
    return {
        "message": f"Adjusted inventory for {len(updated_items)} items",
        "updates": updated_items,
        "timestamp": datetime.now()
    }


if __name__ == "__main__":
    print("🚀 Starting System 2 API (Inventory Management)")
    print("📍 Server: http://localhost:8002")
    print("📖 Docs: http://localhost:8002/docs")
    
    uvicorn.run(
        "system2_api:app",
        host="localhost",
        port=8002,
        reload=True,
        log_level="info"
    )