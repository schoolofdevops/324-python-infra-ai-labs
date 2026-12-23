"""Typed temperature readings and the client that fetches them."""
import httpx
from pydantic import BaseModel, field_validator


class Reading(BaseModel):
    host: str
    temp_c: float

    @field_validator("temp_c")
    @classmethod
    def temp_in_range(cls, value: float) -> float:
        if not -50 <= value <= 150:
            raise ValueError("temp_c out of range")
        return value


def load_reading(payload: dict) -> dict:
    return Reading.model_validate(payload).model_dump()


def make_client(base_url: str) -> httpx.Client:
    return httpx.Client(base_url=base_url, timeout=httpx.Timeout(2.0))
