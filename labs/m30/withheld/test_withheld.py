"""Withheld adversarial fixtures. The agent never sees this folder."""
import json
from pathlib import Path

import pytest

from capcheck.capacity import evaluate_capacity
from capcheck.cli import main

FIXTURES = json.loads((Path(__file__).parent / "withheld.json").read_text())


@pytest.mark.parametrize("case", FIXTURES["capacity"], ids=lambda c: c["name"])
def test_capacity_fixture(case):
    assert evaluate_capacity(case["free_disk_gib"], case["age"]) == case["expected"]


@pytest.mark.parametrize("case", FIXTURES["cli"], ids=lambda c: c["name"])
def test_cli_fixture(case, capsys):
    assert main(case["args"]) == case["exit"]
    assert capsys.readouterr().out.strip() == case["stdout"]
