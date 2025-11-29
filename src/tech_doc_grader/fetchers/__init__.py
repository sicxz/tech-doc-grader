"""Fetchers for retrieving student submissions from URLs or files."""

from .url_fetcher import URLFetcher
from .file_handler import FileHandler

__all__ = ["URLFetcher", "FileHandler"]
