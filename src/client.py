"""
Temporal client for demonstrating the order processing workflow.
This client creates and executes order processing workflows to showcase the complete system.
"""

import asyncio
import sys
import os
import uuid
from datetime import datetime
from temporalio.client import Client
from temporalio.contrib.pydantic import pydantic_data_converter

# Add the parent directory to the Python path so we can import from src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config import Config
from src.models import OrderRequest, OrderItem
from src.workflows import OrderProcessingWorkflow


async def create_sample_order() -> OrderRequest:
    """
    Create a sample order for testing the workflow.
    
    Returns:
        OrderRequest: A sample order with multiple items
    """
    order_id = f"ORD-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    customer_id = f"CUST-{uuid.uuid4().hex[:8].upper()}"
    
    # Create sample order items
    items = [
        OrderItem(
            sku="WIDGET-001",
            name="Premium Widget",
            quantity=2,
            price=499.99
        ),
        OrderItem(
            sku="GADGET-042",
            name="Magic Gadget",
            quantity=1,
            price=1299.99
        ),
        OrderItem(
            sku="DEVICE-123",
            name="Smart Device",
            quantity=1,
            price=3999.99
        )
    ]
    
    return OrderRequest(
        order_id=order_id,
        customer_id=customer_id,
        items=items
    )


async def display_workflow_result(result, workflow_id: str):
    """
    Display the workflow execution results in a formatted manner.
    
    Args:
        result: The workflow execution result
        workflow_id: The workflow ID for UI reference
    """
    print("\n" + "=" * 80)
    print("WORKFLOW EXECUTION COMPLETED")
    print("=" * 80)
    
    print(f"\nWorkflow Summary:")
    print(f"   Order ID: {result.order_id}")
    print(f"   Status: {result.workflow_status}")
    print(f"   Message: {result.message}")
    
    if result.order_confirmation:
        print(f"\nOrder Confirmation:")
        print(f"   Confirmation Number: {result.order_confirmation.confirmation_id}")
        print(f"   Status: {result.order_confirmation.status}")
        print(f"   Total Amount: R{result.order_confirmation.total_amount:.2f}")
    
    if result.system2_response and result.system2_response.system2_order_id:
        print(f"\nSystem 2 Order:")
        print(f"   System 2 Order ID: {result.system2_response.system2_order_id}")
        print(f"   Status: {result.system2_response.order_status}")
        print(f"   Reserved Value: R{result.system2_response.total_reserved_value:.2f}")
        print(f"   Items Reserved: {len(result.system2_response.stock_reservations)}")
    
    if result.inventory_sync:
        print(f"\nInventory Sync:")
        print(f"   Sync Status: {result.inventory_sync.sync_status}")
        print(f"   Items Updated: {result.inventory_sync.items_updated_count}")
    
    if result.stock_items:
        print(f"\nStock Status:")
        for item in result.stock_items:
            status = "Available" if item.status == "available" else "Unavailable"
            print(f"   {item.sku}: {status} (Available: {item.available_quantity})")
    
    print(f"\nTemporal UI:")
    print(f"   http://localhost:8233/namespaces/default/workflows/{workflow_id}")
    print("\n" + "=" * 80)


async def main():
    """
    Main client function that demonstrates the complete order processing workflow.
    
    This function:
    1. Creates a sample order
    2. Connects to Temporal
    3. Executes the workflow
    4. Displays the results
    """
    print("\n" + "=" * 80)
    print("TEMPORAL ORDER PROCESSING DEMO")
    print("=" * 80)
    
    config = Config()
    
    try:
        # Create sample order
        print("\nCreating sample order...")
        order_request = await create_sample_order()
        
        print(f"   Order ID: {order_request.order_id}")
        print(f"   Customer ID: {order_request.customer_id}")
        print(f"   Items ({len(order_request.items)}):")
        total_value = 0
        for item in order_request.items:
            item_total = item.price * item.quantity
            total_value += item_total
            print(f"     - {item.name} (SKU: {item.sku})")
            print(f"       Qty: {item.quantity} x R{item.price:.2f} = R{item_total:.2f}")
        
        print(f"   Total Order Value: R{total_value:.2f}")
        
        # Connect to Temporal
        print(f"\nConnecting to Temporal server...")
        print(f"   Server: {config.temporal.host}:{config.temporal.port}")
        print(f"   Namespace: {config.temporal.namespace}")
        
        client = await Client.connect(
            config.temporal.address,
            namespace=config.temporal.namespace,
            data_converter=pydantic_data_converter
        )
        
        print("Connected to Temporal server successfully")
        
        # Generate workflow ID
        workflow_id = f"order-processing-{order_request.order_id}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        print(f"\nStarting workflow execution...")
        print(f"   Workflow ID: {workflow_id}")
        print(f"   Task Queue: {config.temporal.task_queue}")
        print(f"\nProcessing order through all systems...")
        print("   Step 1: Receiving order in System 1...")
        print("   Step 2: Checking stock in System 2...")
        print("   Step 3: Placing order in System 2...")
        print("   Step 4: Syncing inventory to System 1...")
        
        # Execute workflow
        result = await client.execute_workflow(
            OrderProcessingWorkflow.run,
            order_request,
            id=workflow_id,
            task_queue=config.temporal.task_queue
        )
        
        # Display results
        await display_workflow_result(result, workflow_id)
        
    except Exception as e:
        print(f"\n❌ Workflow execution failed: {e}")
        print("\nPlease ensure:")
        print("   1. Temporal server is running (temporal server start-dev)")
        print("   2. Worker is running (python src/worker.py)")
        print("   3. Mock APIs are running (see startup scripts)")
        raise


if __name__ == "__main__":
    """Entry point for the client demonstration."""
    asyncio.run(main())
