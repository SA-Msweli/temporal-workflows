"""Data models for the ordering workflow."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class OrderItem(BaseModel):
    """Represents an item in an order."""
    
    sku: str = Field(..., description="Stock Keeping Unit identifier")
    name: str = Field(..., description="Human-readable item name")
    quantity: int = Field(..., gt=0, description="Quantity ordered")
    price: float = Field(..., gt=0, description="Price per unit in ZAR")


class OrderRequest(BaseModel):
    """Request to create a new order."""
    
    order_id: str = Field(..., description="Unique order identifier")
    customer_id: str = Field(..., description="Customer identifier")
    items: List[OrderItem] = Field(..., min_items=1, description="Items to order")
    
    @property
    def total_amount(self) -> float:
        """Calculate total order amount."""
        return sum(item.quantity * item.price for item in self.items)


class OrderConfirmation(BaseModel):
    """Confirmation of order receipt from System 1."""
    
    confirmation_id: str = Field(..., description="System 1 confirmation ID")
    order_id: str = Field(..., description="Original order ID")
    customer_id: str = Field(..., description="Customer identifier")
    items: List[OrderItem] = Field(..., description="Confirmed items")
    total_amount: float = Field(..., description="Total order amount")
    status: str = Field(default="confirmed", description="Order status")
    timestamp: datetime = Field(default_factory=datetime.now, description="Confirmation timestamp")


class StockItem(BaseModel):
    """Stock information for an item."""
    
    sku: str = Field(..., description="Stock Keeping Unit identifier")
    requested_quantity: int = Field(..., description="Requested quantity")
    available_quantity: int = Field(..., description="Available stock quantity")
    reserved_quantity: int = Field(..., description="Quantity reserved for this order")
    remaining_quantity: int = Field(..., description="Quantity remaining after reservation")
    status: str = Field(..., description="Stock status (available, low_stock, out_of_stock)")


class System2OrderResponse(BaseModel):
    """Response from System 2 order placement."""
    
    system2_order_id: str = Field(..., description="System 2 order identifier")
    original_confirmation_id: str = Field(..., description="Original System 1 confirmation ID")
    stock_reservations: List[StockItem] = Field(..., description="Stock reservation details")
    order_status: str = Field(..., description="Order status in System 2")
    total_reserved_value: float = Field(..., description="Total value of reserved items")
    timestamp: datetime = Field(default_factory=datetime.now, description="Processing timestamp")


class InventoryUpdate(BaseModel):
    """Inventory update information."""
    
    sku: str = Field(..., description="Stock Keeping Unit identifier")
    previous_quantity: int = Field(..., description="Previous stock quantity")
    new_quantity: int = Field(..., description="Updated stock quantity")
    change_reason: str = Field(..., description="Reason for stock change")


class InventorySyncResponse(BaseModel):
    """Response from inventory synchronization."""
    
    sync_id: str = Field(..., description="Synchronization operation ID")
    system1_confirmation_id: str = Field(..., description="System 1 confirmation ID")
    system2_order_id: str = Field(..., description="System 2 order ID")
    updates: List[InventoryUpdate] = Field(..., description="Inventory updates applied")
    sync_status: str = Field(..., description="Synchronization status")
    items_updated_count: int = Field(..., description="Number of items updated")
    timestamp: datetime = Field(default_factory=datetime.now, description="Sync completion timestamp")


class WorkflowResult(BaseModel):
    """Final result of the ordering workflow."""
    
    order_id: str = Field(..., description="Order ID that was processed")
    workflow_status: str = Field(..., description="Overall workflow status: completed, failed, error")
    order_confirmation: Optional[OrderConfirmation] = Field(None, description="System 1 order confirmation")
    system2_response: Optional[System2OrderResponse] = Field(None, description="System 2 order response")  
    inventory_sync: Optional[InventorySyncResponse] = Field(None, description="Inventory synchronization result")
    stock_items: List[StockItem] = Field(default_factory=list, description="Stock validation results")
    message: str = Field(..., description="Descriptive message about the workflow result")
    total_processing_time: Optional[float] = Field(None, description="Total processing time in seconds")
    
    @property
    def summary(self) -> dict:
        """Get a summary of the workflow execution."""
        base_summary = {
            "order_id": self.order_id,
            "status": self.workflow_status,
            "message": self.message,
            "items_checked": len(self.stock_items)
        }
        
        if self.order_confirmation:
            base_summary.update({
                "system1_confirmation": self.order_confirmation.confirmation_id,
                "items_processed": len(self.order_confirmation.items),
                "total_amount": self.order_confirmation.total_amount,
            })
            
        if self.system2_response:
            base_summary["system2_order"] = self.system2_response.system2_order_id
            
        if self.inventory_sync:
            base_summary["inventory_updates"] = self.inventory_sync.items_updated_count
            
        return base_summary


class OrderPlacementInput(BaseModel):
    """Input for placing an order in System 2."""
    
    order_request: OrderRequest = Field(..., description="Original order request")
    stock_items: List[StockItem] = Field(..., description="Stock validation results")


class InventorySyncInput(BaseModel):
    """Input for syncing inventory updates to System 1."""
    
    system2_response: System2OrderResponse = Field(..., description="System 2 order response")
    order_confirmation: OrderConfirmation = Field(..., description="System 1 order confirmation")