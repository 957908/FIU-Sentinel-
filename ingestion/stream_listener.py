import urllib.request
import time
import json
import queue
from typing import Optional
from utils.logger import setup_logger
import config

logger = setup_logger("stream_listener", "stream.log")

class StreamListener:
    """
    Connects to live transaction feed (Producer Thread) and pushes
    incoming transaction strings to a thread-safe Queue.
    """
    def __init__(self, target_queue: queue.Queue, url: str = config.STREAM_URL):
        self.queue = target_queue
        self.url = url
        self.running = False
        self.reconnect_delay = config.STREAM_RECONNECT_DELAY

    def start_listening(self) -> None:
        self.running = True
        backoff = self.reconnect_delay
        
        while self.running:
            try:
                logger.info("Opening stream reader connection to %s", self.url)
                req = urllib.request.Request(self.url, headers={'User-Agent': 'AntigravityFIU/1.0'})
                with urllib.request.urlopen(req, timeout=10.0) as response:
                    backoff = self.reconnect_delay  # Reset backoff on successful connect
                    logger.info("Connection established. Reading incoming lines...")
                    
                    while self.running:
                        line = response.readline()
                        if not line:
                            logger.info("Stream connection ended by server.")
                            break
                        
                        line_str = line.decode("utf-8").strip()
                        if line_str:
                            try:
                                # Ensure queue does not overflow and block producer thread
                                self.queue.put(line_str, block=True, timeout=2.0)
                            except queue.Full:
                                logger.warning("Queue overflow. Dropping incoming line to prevent memory leakage.")
            except Exception as e:
                logger.error("Stream reader exception: %s. Reconnecting in %.1fs...", str(e), backoff)
                time.sleep(backoff)
                backoff = min(backoff * 2.0, 60.0)  # Exponential backoff up to 1 minute

    def stop_listening(self) -> None:
        self.running = False
        logger.info("Stream listener listener flag disabled.")
