import sys
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audio_filters import FILTERS, apply_filter  # noqa: E402

RATE = 16000


def gain(name, frequency):
    """How much of a pure tone is left after filtering, ignoring the edges."""
    t = np.arange(RATE * 2) / RATE
    tone = np.sin(2 * np.pi * frequency * t)
    middle = slice(RATE // 2, -RATE // 2)
    return np.std(apply_filter(tone, RATE, *FILTERS[name])[middle]) / np.std(tone[middle])


@pytest.mark.parametrize("name, kept, removed", [
    ("lowpass", 500, 7000),
    ("highpass", 2000, 50),
    ("bandpass", 1000, 60),
    ("bandpass", 1000, 7000),
    ("bandstop", 200, 1500),
    ("notch", 200, 50),
])
def test_keeps_and_removes_the_right_frequencies(name, kept, removed):
    assert gain(name, kept) > 0.95
    assert gain(name, removed) < 0.05


def test_cutoff_above_nyquist_is_rejected():
    with pytest.raises(ValueError):
        apply_filter(np.zeros(1000), 6000, "lowpass", (4000,))


@pytest.mark.parametrize("name", FILTERS)
def test_app_runs_with_every_filter(name):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.radio[0].set_value(name).run()
    assert not app.exception
