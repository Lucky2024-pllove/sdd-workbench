"""Shared local and team project services."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("my-ai-project-spec")
except PackageNotFoundError:
    __version__ = "source"
