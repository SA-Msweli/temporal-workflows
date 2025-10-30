"""
Order processing workflow for Temporal demonstrating cross-system API coordination.
This workflow orchestrates the complete order flow from frontend to System 1 to System 2 and back.
"""

from datetime import timedelta
from typing import List

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from src.models import OrderRequest, WorkflowResult, OrderItem
    from src.activities import (
        receive_order_in_system1,
        check_stock_in_system2,
        place_order_in_system2,
        sync_inventory_to_system1
    )


@workflow.defn
class OrderProcessingWorkflow:
    """
    Main workflow for processing customer orders across multiple systems.
    
    This workflow implements the use case: frontend -> System 1 -> System 2 -> System 1 sync
    with proper error handling, timeouts, and retry policies following Temporal best practices.
    """
    
    @workflow.run
    async def run(self, order_request: OrderRequest) -> WorkflowResult:
        """
        Execute the complete order processing workflow.
        
        Workflow Steps:
        1. Receive order in System 1 (backend order management)
        2. Check stock availability in System 2 (inventory management)
        3. Place order in System 2 if stock is available
        4. Sync inventory updates back to System 1
        
        Args:
            order_request: The order request from the frontend
            
        Returns:
            WorkflowResult: Complete workflow execution result with status and details
            
        Raises:
            workflow.ApplicationError: For business logic failures
            workflow.ActivityError: For activity execution failures
        """
        workflow.logger.info(f"Starting order processing workflow for order {order_request.order_id}")
        
        try:
            workflow.logger.info("Step 1: Receiving order in System 1...")
            order_confirmation = await workflow.execute_activity(
                receive_order_in_system1,
                order_request,
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=RetryPolicy(
                    initial_interval=timedelta(seconds=10),
                    maximum_interval=timedelta(seconds=60),
                    maximum_attempts=3,
                    backoff_coefficient=2.0
                )
            )
            
            workflow.logger.info(
                f"Order received in System 1. Confirmation: {order_confirmation.confirmation_id}"
            )
            
            workflow.logger.info("Step 2: Checking stock availability in System 2...")
            stock_items = await workflow.execute_activity(
                check_stock_in_system2,
                order_request,
                start_to_close_timeout=timedelta(seconds=45),
                retry_policy=RetryPolicy(
                    initial_interval=timedelta(seconds=2),
                    maximum_interval=timedelta(seconds=15),
                    maximum_attempts=3
                )
            )
            
            all_available = all(item.status == "available" for item in stock_items)
            if all_available:
                workflow.logger.info("All items are in stock in System 2")
            else:
                unavailable_items = [item.sku for item in stock_items if item.status != "available"]
                workflow.logger.warning(f"Some items unavailable: {unavailable_items}")
            
            workflow.logger.info("Step 3: Attempting to place order in System 2...")
            system2_response = await workflow.execute_activity(
                place_order_in_system2,
                order_confirmation,
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(
                    initial_interval=timedelta(seconds=5),
                    maximum_interval=timedelta(seconds=5),
                    maximum_attempts=2
                )
            )
            
            if system2_response.order_status == "confirmed":
                workflow.logger.info(
                    f"Order placed successfully in System 2. Order ID: {system2_response.system2_order_id}"
                )
            else:
                workflow.logger.error(f"Order placement failed in System 2: {system2_response.order_status}")
            
            workflow.logger.info("Step 4: Syncing inventory updates to System 1...")
            inventory_sync = await workflow.execute_activity(
                sync_inventory_to_system1,
                system2_response,
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=RetryPolicy(
                    initial_interval=timedelta(seconds=1),
                    maximum_interval=timedelta(seconds=10),
                    maximum_attempts=3
                )
            )
            
            if inventory_sync.sync_status == "completed":
                workflow.logger.info("Inventory synchronization completed successfully")
            else:
                workflow.logger.error(f"Inventory sync failed: {inventory_sync.sync_status}")
            
            result = WorkflowResult(
                order_id=order_request.order_id,
                workflow_status="completed" if inventory_sync.sync_status == "completed" else "failed",
                order_confirmation=order_confirmation,
                system2_response=system2_response,
                inventory_sync=inventory_sync,
                stock_items=stock_items,
                message=self._generate_result_message(system2_response, inventory_sync)
            )
            
            if result.workflow_status == "completed":
                workflow.logger.info(
                    f"Workflow completed successfully for order {order_request.order_id}. "
                    f"Final status: {order_confirmation.status}"
                )
            else:
                workflow.logger.error(
                    f"Workflow failed for order {order_request.order_id}. "
                    f"Reason: {result.message}"
                )
            
            return result
            
        except Exception as e:
            error_message = f"Workflow execution failed: {str(e)}"
            workflow.logger.error(f"{error_message}")
            
            result = WorkflowResult(
                order_id=order_request.order_id,
                workflow_status="error",
                order_confirmation=None,
                system2_response=None,
                inventory_sync=None,
                stock_items=[],
                message=error_message
            )
            
            return result
    
    def _generate_result_message(self, system2_response, inventory_sync) -> str:
        """Generate a descriptive message for the workflow result."""
        if inventory_sync.sync_status == "completed":
            if system2_response.order_status == "confirmed":
                return (
                    f"Order successfully processed and confirmed. "
                    f"System 2 Order ID: {system2_response.system2_order_id}. "
                    f"Total reserved value: R{system2_response.total_reserved_value:.2f}"
                )
            else:
                return f"Order failed: {system2_response.order_status}"
        else:
            return f"Inventory synchronization failed: {inventory_sync.sync_status}"
