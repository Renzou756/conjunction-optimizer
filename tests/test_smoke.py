"""Smoke test: the package and its subpackages import, and the version is set."""

import importlib

import conjopt

SUBPACKAGES = ["data", "geometry", "pc", "risk", "optimize", "screen", "sim"]


def test_version() -> None:
    assert conjopt.__version__ == "0.0.1"


def test_subpackages_import() -> None:
    for name in SUBPACKAGES:
        module = importlib.import_module(f"conjopt.{name}")
        assert module.__doc__, f"conjopt.{name} is missing its docstring"
