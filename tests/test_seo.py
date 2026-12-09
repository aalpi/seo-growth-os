"""Expose the existing smoke suite to unittest's default test*.py discovery."""

from smoke_test import SmokeTests

__all__ = ["SmokeTests"]
