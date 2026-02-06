from fastapi import FastAPI, Query
from app.service import RateService
from datetime import date
from typing import Literal
from app.logger import logger


app = FastAPI()


@app.get("/health")
def health():
    """

    """
    logger.info("Check health !")
    return {"status": "ok"}


@app.get("/summary")
def summary(start_date: date = Query(), end_date: date = Query(), breakdown: Literal['day'] = Query(None)):
    """

    """
    logger.info(f"Requested rate data for date range {start_date = }, {end_date = }.")
    rates = RateService(start_date, end_date, breakdown)
    data = rates.collect_formated_rates()

    return {"data": data}