
import logging
import queue


class QueueHandler(logging.Handler):

    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record):
        try:
            message = self.format(record)
            self.log_queue.put(message)
        except Exception:
            self.handleError(record)
