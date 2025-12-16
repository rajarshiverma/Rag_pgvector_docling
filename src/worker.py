import asyncio
from arq import create_pool
from arq.connections import RedisSettings
from src.ingestion.orchestrator import ingest_directory
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

# ARQ Worker Settings
async def startup(ctx):
    logger.info("Background Worker Started.")

async def shutdown(ctx):
    logger.info("Background Worker Stopping.")

async def task_ingest_directory(ctx, directory_path: str):
    """
    Background task to run ingestion.
    """
    logger.info(f"Starting background ingestion for: {directory_path}")
    try:
        # We assume ingest_directory is synchronous, so we run it in a thread/process if needed, 
        # but for simplicity in this demo, we call it directly. 
        # Ideally, use run_in_executor for heavy CPU tasks.
        ingest_directory(directory_path)
        logger.info(f"Background ingestion finished for: {directory_path}")
        return "Values ingested successfully"
    except Exception as e:
        logger.error(f"Background ingestion failed: {e}")
        raise e

# Worker Configuration
class WorkerSettings:
    functions = [task_ingest_directory]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings(host='localhost', port=6379)

if __name__ == '__main__':
    # Entry point to run the worker: `python src/worker.py`
    # Or use `arq src.worker.WorkerSettings`
    import sys
    from arq.worker import run_worker
    sys.exit(run_worker(WorkerSettings))
