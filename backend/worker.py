import logging
import signal
from threading import Event
import time

from backend.auth import engine
from backend.jobs import tick
from backend.notices import deliver

if __name__ == "__main__":
    stopped = Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stopped.set())
    while not stopped.is_set():
        try:
            tick(engine)
            deliver(engine, int(time.time()))
        except Exception as error:
            logging.error("worker failure %s", type(error).__name__)
        stopped.wait(5)
