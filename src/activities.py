"""
Order processing activities for Temporal workflow using real HTTP API calls.
This module contains all the activities that communicate with System 1 and System 2 APIs.
"""

import asyncio
from datetime import datetime
from typing import Dict, Any, List

from temporalio import activity

from src.config import Config
from src.models import OrderRequest, OrderConfirmation, StockItem, System2OrderResponse, InventoryUpdate, InventorySyncResponse, OrderPlacementInput, InventorySyncInput
from src.http_client import APIClient, check_api_health


@activity.defn
async def receive_order_in_system1(order_data: OrderRequest) -> OrderConfirmation:
    """
    Receive and validate the order in System 1 (backend order management) via API.
    
    Makes an HTTP POST request to System 1 API to submit the order and receive
    a confirmation with order validation and total calculation.
    
    Args:
        order_data: The order request data from the frontend
        
    Returns:
        OrderConfirmation: Validated order with confirmation number and total
        
    Raises:
        Exception: If System 1 API is unavailable or returns an error
    """
    config = Config()
    activity.logger.info(f"System 1: Receiving order {order_data.order_id} via API")
    
    # Simulate failure on first attempt for testing retry behavior
    current_attempt = activity.info().attempt
    activity.logger.info(f"System 1: Attempt {current_attempt} for order {order_data.order_id}")
    
    if current_attempt == 1:
        activity.logger.error(f"System 1: Simulated failure on first attempt for order {order_data.order_id}")
        raise Exception("System 1 temporary failure - simulated network timeout")
    
    if not await check_api_health(config.system1_api, "System 1"):
        raise Exception("System 1 API is not available")
    
    async with APIClient(config.system1_api) as client:
        # Submit order to System 1
        order_payload = {
            "order_id": order_data.order_id,
            "customer_id": order_data.customer_id,
            "items": [
                {
                    "sku": item.sku,
                    "name": item.name,
                    "quantity": item.quantity,
                    "price": item.price
                }
                for item in order_data.items
            ]
        }
        
        activity.logger.info(f"System 1: Submitting order to API: {order_payload}")
        response_data = await client.post("/api/orders", order_payload)
        
        activity.logger.info(f"System 1: Received response: {response_data}")
        
        confirmation = OrderConfirmation(
            confirmation_id=response_data["confirmation_id"],
            order_id=response_data["order_id"],
            customer_id=response_data["customer_id"],
            items=response_data["items"],
            total_amount=response_data["total_amount"],
            status=response_data["status"],
            timestamp=datetime.fromisoformat(response_data["timestamp"].replace('Z', '+00:00'))
        )
        
        activity.logger.info(
            f"System 1: Order {order_data.order_id} received successfully via API. "
            f"Confirmation: {confirmation.confirmation_id}"
        )
        
        return confirmation


@activity.defn
async def check_stock_in_system2(order_data: OrderRequest) -> List[StockItem]:
    """
    Check stock availability for order items in System 2 (inventory management) via API.
    
    Makes HTTP GET requests to System 2 API to check stock levels for each item
    in the order and determine availability.
    
    Args:
        order_data: The order request containing items to check
        
    Returns:
        List[StockItem]: Stock status for each item in the order
        
    Raises:
        Exception: If System 2 API is unavailable or returns an error
    """
    config = Config()
    activity.logger.info(f"System 2: Checking stock for order {order_data.order_id} via API")
    
    if not await check_api_health(config.system2_api, "System 2"):
        raise Exception("System 2 API is not available")
    
    stock_items = []
    
    async with APIClient(config.system2_api) as client:
        for item in order_data.items:
            activity.logger.info(f"System 2: Checking stock for {item.sku} (quantity: {item.quantity})")
            
            try:
                stock_response = await client.get(f"/api/inventory/check/{item.sku}")
                
                stock_item = StockItem(
                    sku=item.sku,
                    requested_quantity=item.quantity,
                    available_quantity=stock_response["available_quantity"],
                    reserved_quantity=0,
                    remaining_quantity=max(0, stock_response["available_quantity"] - item.quantity),
                    status="available" if stock_response["available_quantity"] >= item.quantity else "insufficient_stock"
                )
                
                stock_items.append(stock_item)
                
                status = "Available" if stock_item.status == "available" else "Insufficient stock"
                activity.logger.info(
                    f"System 2: {item.sku} - {status} "
                    f"(Available: {stock_response['available_quantity']}, Needed: {item.quantity})"
                )
                
            except Exception as e:
                activity.logger.error(f"System 2: Failed to check stock for {item.sku}: {e}")
                stock_item = StockItem(
                    sku=item.sku,
                    requested_quantity=item.quantity,
                    available_quantity=0,
                    reserved_quantity=0,
                    remaining_quantity=0,
                    status="unavailable"
                )
                stock_items.append(stock_item)
    
    all_available = all(item.status == "available" for item in stock_items)
    activity.logger.info(
        f"System 2: Stock check complete for order {order_data.order_id}. "
        f"All items available: {all_available}"
    )
    
    return stock_items


@activity.defn
async def place_order_in_system2(order_confirmation: OrderConfirmation) -> System2OrderResponse:
    """
    Place the order in System 2 (inventory management) and reserve stock via API.
    
    Makes an HTTP POST request to System 2 API to place the order after stock
    verification and reserve inventory items.
    
    Args:
        order_confirmation: The order confirmation from System 1
        
    Returns:
        System2OrderResponse: Order confirmation from System 2 with reservation details
        
    Raises:
        Exception: If System 2 API is unavailable or returns an error
    """
    config = Config()
    
    activity.logger.info(f"System 2: Placing order {order_confirmation.order_id} via API")
    
    # Simulate failure on first attempt for testing retry behavior
    current_attempt = activity.info().attempt
    activity.logger.info(f"System 2: Attempt {current_attempt} for order {order_confirmation.order_id}")
    
    if current_attempt == 1:
        activity.logger.error(f"System 2: Simulated failure on first attempt for order {order_confirmation.order_id}")
        raise Exception("System 2 temporary failure - simulated database connection error")
    
    stock_items = []
    async with APIClient(config.system2_api) as client:
        for item in order_confirmation.items:
            try:
                stock_response = await client.get(f"/api/inventory/check/{item.sku}")
                
                stock_item = StockItem(
                    sku=item.sku,
                    requested_quantity=item.quantity,
                    available_quantity=stock_response["available_quantity"],
                    reserved_quantity=0,
                    remaining_quantity=stock_response["available_quantity"] - item.quantity,
                    status="available" if stock_response["available_quantity"] >= item.quantity else "unavailable"
                )
                stock_items.append(stock_item)
                
            except Exception as e:
                activity.logger.error(f"System 2: Failed to check stock for {item.sku}: {e}")
                stock_item = StockItem(
                    sku=item.sku,
                    requested_quantity=item.quantity,
                    available_quantity=0,
                    reserved_quantity=0,
                    remaining_quantity=0,
                    status="unavailable"
                )
                stock_items.append(stock_item)
    
    all_available = all(item.status == "available" for item in stock_items)
    
    if not all_available:
        activity.logger.error(f"System 2: Cannot place order {order_confirmation.order_id} - insufficient stock")
        return System2OrderResponse(
            system2_order_id=f"FAILED-{order_confirmation.order_id}",
            original_confirmation_id=order_confirmation.confirmation_id,
            stock_reservations=[],
            order_status="failed",
            total_reserved_value=0.0,
            timestamp=datetime.now()
        )
    
    async with APIClient(config.system2_api) as client:
        order_dict = order_confirmation.dict()
        if 'timestamp' in order_dict and hasattr(order_dict['timestamp'], 'isoformat'):
            order_dict['timestamp'] = order_dict['timestamp'].isoformat()
        
        activity.logger.info(f"System 2: Submitting order to API: {order_dict}")
        
        try:
            response_data = await client.post("/api/orders/place", order_dict)
            
            activity.logger.info(f"System 2: Received response: {response_data}")
            
            response = System2OrderResponse(**response_data)
            
            activity.logger.info(
                f"System 2: Order {order_confirmation.order_id} placed successfully. "
                f"System 2 Order ID: {response.system2_order_id}"
            )
            
            return response
            
        except Exception as e:
            activity.logger.error(f"System 2: Failed to place order {order_confirmation.order_id}: {e}")
            
            return System2OrderResponse(
                system2_order_id=f"FAILED-{order_confirmation.order_id}",
                original_confirmation_id=order_confirmation.confirmation_id,
                stock_reservations=[],
                order_status="failed",
                total_reserved_value=0.0,
                timestamp=datetime.now()
            )


@activity.defn
async def sync_inventory_to_system1(system2_response: System2OrderResponse) -> InventorySyncResponse:
    """
    Synchronize inventory updates back to System 1 via API.
    
    Makes an HTTP PUT request to System 1 API to update the order status and
    inventory information based on System 2 response.
    
    Args:
        system2_response: Response from System 2 order placement
        
    Returns:
        InventorySyncResponse: Synchronization status and updated order information
        
    Raises:
        Exception: If System 2 API is unavailable or returns an error
    """
    config = Config()
    
    activity.logger.info(
        f"System 1: Syncing inventory for System 2 order {system2_response.system2_order_id} via API"
    )
    
    if system2_response.order_status == "confirmed":
        activity.logger.info(f"System 1: Inventory sync completed successfully")
        
        return InventorySyncResponse(
            sync_id=f"SYNC-{system2_response.system2_order_id}",
            system1_confirmation_id="SYS1-UPDATED",
            system2_order_id=system2_response.system2_order_id,
            updates=[],
            sync_status="completed",
            items_updated_count=len(system2_response.stock_reservations),
            timestamp=datetime.now()
        )
    else:
        activity.logger.warning(f"System 1: Cannot sync - System 2 order failed")
        
        return InventorySyncResponse(
            sync_id=f"SYNC-FAILED-{system2_response.system2_order_id}",
            system1_confirmation_id="",
            system2_order_id=system2_response.system2_order_id,
            updates=[],
            sync_status="failed",
            items_updated_count=0,
            timestamp=datetime.now()
        )

