#!/usr/bin/env python3

import os
import sys
import logging
import time
from datetime import datetime, timedelta
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.aggregator import DataAggregator

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def run_aggregation_job():
    """Job function to run aggregation"""
    logger.info("=== Starting scheduled aggregation job ===")
    
    aggregator = DataAggregator()
    
    try:
        success = aggregator.run_aggregation()
        if success:
            logger.info("=== Aggregation job completed successfully ===")
        else:
            logger.error("=== Aggregation job failed ===")
    except Exception as e:
        logger.error(f"=== Aggregation job crashed: {e} ===")

def run_manual_aggregation(window_time: str = None):
    """Run aggregation manually for a specific time"""
    
    if window_time:
        try:
            target_time = datetime.fromisoformat(window_time)
            logger.info(f"Running manual aggregation for time: {target_time}")
        except ValueError:
            logger.error(f"Invalid time format: {window_time}. Use ISO format like '2025-09-05T10:00:00'")
            return
    else:
        target_time = None
        logger.info("Running manual aggregation for current time")
    
    aggregator = DataAggregator()
    success = aggregator.run_aggregation(target_time)
    
    if success:
        logger.info("Manual aggregation completed successfully")
    else:
        logger.error("Manual aggregation failed")

def run_backfill(start_time: str, end_time: str):
    """Run backfill for a time range"""
    
    try:
        start_dt = datetime.fromisoformat(start_time)
        end_dt = datetime.fromisoformat(end_time)
    except ValueError as e:
        logger.error(f"Invalid time format: {e}")
        return
    
    logger.info(f"Running backfill from {start_dt} to {end_dt}")
    
    aggregator = DataAggregator()
    current = aggregator.align_to_window(start_dt)
    
    success_count = 0
    total_count = 0
    
    while current < end_dt:
        total_count += 1
        logger.info(f"Processing backfill window: {current}")
        
        try:
            success = aggregator.run_aggregation(current + timedelta(minutes=30))  # Process this window
            if success:
                success_count += 1
            time.sleep(1)  # Small delay to avoid overwhelming the database
        except Exception as e:
            logger.error(f"Error processing window {current}: {e}")
        
        current += timedelta(minutes=30)
    
    logger.info(f"Backfill completed: {success_count}/{total_count} windows processed successfully")

def main():
    """Main function"""
    
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python main.py scheduler              # Run scheduler")
        print("  python main.py manual [time]          # Run once (optional ISO time)")
        print("  python main.py backfill start end     # Backfill time range")
        return
    
    command = sys.argv[1]
    
    if command == "scheduler":
        logger.info("Starting aggregator scheduler")
        logger.info("Will run every 30 minutes at :00 and :30")
        
        scheduler = BlockingScheduler()
        
        # Add job to run every 30 minutes at :00 and :30
        scheduler.add_job(
            run_aggregation_job,
            trigger=CronTrigger(minute='0,30'),
            id='aggregation_job',
            name='Data Aggregation Job',
            misfire_grace_time=300  # 5 minutes grace time
        )
        
        try:
            scheduler.start()
        except KeyboardInterrupt:
            logger.info("Scheduler stopped by user")
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
    
    elif command == "manual":
        target_time = sys.argv[2] if len(sys.argv) > 2 else None
        run_manual_aggregation(target_time)
    
    elif command == "backfill":
        if len(sys.argv) != 4:
            print("Usage: python main.py backfill <start_time> <end_time>")
            print("Example: python main.py backfill '2025-09-05T00:00:00' '2025-09-05T23:59:59'")
            return
        
        start_time = sys.argv[2]
        end_time = sys.argv[3]
        run_backfill(start_time, end_time)
    
    else:
        print(f"Unknown command: {command}")
        print("Available commands: scheduler, manual, backfill")

if __name__ == "__main__":
    main()