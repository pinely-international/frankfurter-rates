import logging

logger = logging.getLogger("rates")
logger.setLevel(logging.INFO)
formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - [%(filename)s:%(lineno)d] - %(message)s"
)

file_handler = logging.FileHandler("rates.log")
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)
logger.propagate = False
