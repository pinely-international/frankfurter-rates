from datetime import date
from typing import Literal

from fastapi import FastAPI, Query

from app.logger import logger
from app.service import RateService, DataPresentation

app = FastAPI()


@app.get("/health")
def health():
    """
    Health check endpoint.
    """
    logger.info("Check health !")
    return {"status": "ok"}


@app.get("/summary")
def summary(start_date: date = Query(), end_date: date = Query(), breakdown: Literal['day'] = Query(None)):
    """
    Rates info retrieval endpoint, based on provided date range and breakdown.
    """
    logger.info(f"Requested rate data for date range {start_date = }, {end_date = }.")
    rates = RateService(start_date, end_date, breakdown)
    data = rates.collect_formated_rates()
    DataPresentation().print_rates(data)

    return {"data": data}
