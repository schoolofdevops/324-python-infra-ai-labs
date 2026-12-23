"""Typed temperature readings and the client that fetches them."""
import httpx
from pydantic import BaseModel, validator


class Reading(BaseModel):
    host: str
    temp_c: float

    @validator("temp_c")
    def temp_in_range(cls, value):
        if not -50 <= value <= 150:
            raise ValueError("temp_c out of range")
        return value


def load_reading(payload: dict) -> dict:
    return Reading.parse_obj(payload).dict()


def make_client(base_url: str) -> httpx.Client:
    return httpx.Client(base_url=base_url, timeout=2.0, retries=3)
