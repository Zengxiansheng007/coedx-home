"""Run the isolated staged-interview scenarios in the repository unittest job."""
from pathlib import Path
import unittest


def load_tests(loader, suite, pattern):
    scenarios = Path(__file__).resolve().with_name("test-grill-stage")
    return unittest.TestLoader().discover(str(scenarios), pattern="test_*.py")

