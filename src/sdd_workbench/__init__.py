"""Shared local and team project services."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("sdd-workbench")
except PackageNotFoundError:
    __version__ = "source"
