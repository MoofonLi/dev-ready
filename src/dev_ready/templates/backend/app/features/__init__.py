"""One folder per feature. How features may connect is in docs/architecture.md."""

from importlib import import_module
from pathlib import Path


def load_feature_models() -> None:
    """Import every feature's tables, so that Alembic sees them all."""
    root = Path(__path__[0])
    found = [*root.glob("*/models.py"), *root.glob("*/models/__init__.py")]
    for models in sorted(found):
        import_module(f"{__name__}.{models.relative_to(root).parts[0]}.models")
