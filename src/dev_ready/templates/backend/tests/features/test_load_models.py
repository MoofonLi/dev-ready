import sys
from pathlib import Path

import pytest

from app import features


def test_load_feature_models_imports_every_feature(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    loaded = [f"app.features.{name}.models" for name in ("sample_one", "sample_two")]
    for name in ("sample_one", "sample_two"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "models.py").touch()
    (tmp_path / "sample_without_tables").mkdir()
    monkeypatch.setattr(features, "__path__", [str(tmp_path)])

    try:
        features.load_feature_models()
        assert [name for name in sys.modules if name in loaded] == loaded
    finally:
        for name in [each for each in sys.modules if ".features.sample_" in each]:
            del sys.modules[name]
