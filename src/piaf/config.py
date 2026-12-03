"""Config loading and path resolution."""

from __future__ import annotations

import os

import yaml


def repo_root() -> str:
    # .../src/piaf/config.py -> repo root is three levels up
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load_yaml(path: str):
    with open(path) as f:
        return yaml.safe_load(f)


def resolve(path: str, root: str | None = None) -> str:
    root = root or repo_root()
    return path if os.path.isabs(path) else os.path.join(root, path)
