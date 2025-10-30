"""
Temporal worker service for running order processing workflows and activities.
This worker connects to the Temporal server and executes workflows and activities.
"""

import asyncio
import logging
import sys
import os
from concurrent.futures import ThreadPoolExecutor
from temporalio import activity
from temporalio.client import Client
from temporalio.worker import Worker
from temporalio.contrib.pydantic import pydantic_data_converter

# Add the parent directory to the Python path so we can import from src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.config import Config
from src.workflows import OrderProcessingWorkflow
from src.activities import (
    receive_order_in_system1,
    check_stock_in_system2,
    place_order_in_system2,
    sync_inventory_to_system1
)


async def main():
    """
    Start the Temporal worker to handle order processing workflows and activities.
    
    The worker connects to the Temporal server and registers workflows and activities
    for execution. It runs indefinitely until stopped.
    """
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    config = Config()
    
    logger.info("Starting Temporal worker...")
    logger.info(f"   Temporal Server: {config.temporal.host}:{config.temporal.port}")
    logger.info(f"   Namespace: {config.temporal.namespace}")
    logger.info(f"   Task Queue: {config.temporal.task_queue}")
    
    try:
        client = await Client.connect(
            config.temporal.address,
            namespace=config.temporal.namespace,
            data_converter=pydantic_data_converter
        )
        
        logger.info("Connected to Temporal server successfully")
        
        worker = Worker(
            client,
            task_queue=config.temporal.task_queue,
            workflows=[OrderProcessingWorkflow],
            activities=[
                receive_order_in_system1,
                check_stock_in_system2,
                place_order_in_system2,
                sync_inventory_to_system1
            ],
            activity_executor=ThreadPoolExecutor(max_workers=4),
            max_concurrent_activities=10
        )
        
        logger.info("Worker configured successfully with:")
        logger.info("   - OrderProcessingWorkflow")
        logger.info("   - 4 order processing activities")
        logger.info("   - ThreadPool executor with 4 workers")
        logger.info("   - Max 10 concurrent activities")
        
        logger.info("Starting worker... (Press Ctrl+C to stop)")
        await worker.run()
        
    except KeyboardInterrupt:
        logger.info("Worker stopped by user")
    except Exception as e:
        logger.error(f"Worker failed to start: {e}")
        raise


if __name__ == "__main__":
    """Entry point for the worker service."""
    asyncio.run(main())
