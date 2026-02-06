import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin

import requests
from fastapi import HTTPException
from requests.exceptions import RequestException

from app.constants import BaseConstants as constants
from app.utils import CallRateLimit
from configs.settings import settings
from app.logger import logger
from rich.console import Console
from rich.table import Table


class FrankFurterInterface:
    """
    Interface for FrankFurter API calls management.
    """

    def __init__(self, start_date: date, end_date: date):
        self.start_date = start_date
        self.end_date = end_date

    @CallRateLimit(constants.LIMIT_CALL_COUNT, constants.LIMIT_RESET_PERIOD)
    def get_date_rates(self):
        """
        Retrieve rates info for provided date range from FrankFurter.
        """
        base_url = settings.frankfurter_base_url
        frankfurter_url = urljoin(base_url, f"{self.start_date}..{self.end_date}")

        try:
            response = requests.get(frankfurter_url, params=constants.BASE_CURRENCIES)
            response.raise_for_status()
            data = response.json().get("rates")

            return data
        except (RequestException, ValueError) as e:
            logger.info(f"Failed to retrieve data from the FrankFurter. {e = }")

        return None


class RateService:
    """
    Collects the logic to get the rates, based on provided start_date, end_date
    """

    def __init__(self, start_date: date, end_date: date, breakdown=None):
        self.start_date = start_date
        self.end_date = end_date
        self.breakdown = breakdown

    def collect_formated_rates(self) -> dict:
        """
        Formats already retrieved rates data.
        """
        rate_data = self.get_rates()

        if not rate_data:
            raise HTTPException(detail="data not found", status_code=404)

        sorted_rates = sorted(rate_data.items(), key=lambda day: datetime.strptime(day[0], "%Y-%m-%d"))
        formated_rates = self.collect_total_data(sorted_rates)

        if not self.breakdown:
            return formated_rates

        daily_rates = self.collect_daily_rates(sorted_rates)
        formated_rates["days"] = daily_rates

        return formated_rates

    def get_rates(self) -> dict:
        """
        Collects rates data from FrankFurter.
        Fallback to local stored data in case if FrankFurter is not available.
        """
        frankfurter = FrankFurterInterface(self.start_date, self.end_date)
        rates = frankfurter.get_date_rates()

        if not rates:
            rates = self.get_local_date_rates()

        return rates

    def get_local_date_rates(self) -> list[dict]:
        """
        Loads local stored rates info.
        Filters by provided date range
        """
        file_path = os.path.join(Path(__file__).resolve().parent.parent, Path(settings.static_rates_file))

        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        filtered_data = {k: v for k, v in data.items() if
                         self.start_date <= datetime.strptime(k, "%Y-%m-%d").date() <= self.end_date}
        return filtered_data

    @staticmethod
    def get_pct_change(current_value: float, prev_value: float) -> Optional[float]:
        """
        Calculate rate changes percentage.
        """
        try:
            return (current_value - prev_value) / prev_value * 100
        except (ZeroDivisionError, TypeError) as e:
            logger.warning(f"Failed to get pct_change. {current_value = }, {prev_value = }, {e = }")
            return None

    def collect_daily_rates(self, sorted_rates: list) -> list[dict]:
        """
        if `breakdown=day`, collects daily rate info.
        """
        prev_value = None
        daily_rates = []

        for date, value in sorted_rates:
            item = {}
            value = value.get("USD")
            item["date"] = date
            item["rate"] = value
            item["pct_change"] = self.get_pct_change(value, prev_value)
            prev_value = value
            daily_rates.append(item)

        return daily_rates

    def collect_total_data(self, sorted_rates: list) -> dict:
        """
        Collects total rate info.
        """
        first_date, first_value = sorted_rates[0]
        last_date, last_value = sorted_rates[-1]
        rates = [i[1].get("USD") for i in sorted_rates]

        total_pct_change = self.get_pct_change(last_value.get("USD"), first_value.get("USD"))
        mean_rate = sum(rates) / len(rates)

        collected_info = {
            "start_date": first_date,
            "end_date": last_date,
            "total_pct_change": total_pct_change,
            "mean_rate": mean_rate,
        }

        return collected_info


class DataPresentation:
    """
    Collect the data presentation logic.
    """

    @staticmethod
    def print_sumary(data: dict, console: Console) -> None:
        """
        Prints the main total values.
        """
        console.print("[bold underline]Total Summary[/bold underline]")
        console.print(f"Start date      : {data.get('start_date')}")
        console.print(f"End date        : {data.get('end_date')}")
        console.print(f"Mean rate       : {data.get('mean_rate'):.4f}")
        console.print(f"Total % change  : {data.get('total_pct_change'):.2f}%")
        console.print("\n")

    @staticmethod
    def print_daily_info(data: dict, console: Console) -> None:
        """
        Print daily values.
        """
        if "days" in data:
            table = Table(title="Daily Rates (EUR -> USD)")
            table.add_column("Date", justify="center")
            table.add_column("Rate", justify="right")
            table.add_column("% Change", justify="right")

            for row in data["days"]:
                pct = f"{row['pct_change']:.2f}%" if row["pct_change"] is not None else "N/A"
                table.add_row(row["date"], f"{row['rate']:.4f}", pct)

            console.print(table)

    def print_rates(self, data: dict) -> None:
        """
        Presents overall data in the terminal.
        """
        console = Console()

        self.print_sumary(data, console)
        self.print_daily_info(data, console)
