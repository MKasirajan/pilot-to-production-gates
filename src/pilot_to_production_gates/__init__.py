"""Pilot to production gates: is an AI pilot ready to become a service someone owns?

A pilot is assessed against six gates. Each gate asks a few questions and names
the evidence that counts; a pilot passes a gate when that evidence exists.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("pilot-to-production-gates")
except PackageNotFoundError:  # running from a source tree without installing
    __version__ = "0.0.0"

__all__ = ["__version__"]
