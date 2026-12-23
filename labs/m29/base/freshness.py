"""Is a reading fresh enough to trust?"""

MAX_AGE_SECONDS = 300


def is_fresh(age_seconds: float) -> bool:
    return 0 <= age_seconds <= MAX_AGE_SECONDS
