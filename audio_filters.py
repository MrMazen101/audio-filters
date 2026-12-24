"""Apply five classic filters to a recording and compare the results.

    python audio_filters.py recording.wav
    python audio_filters.py --demo
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf
from scipy.signal import butter, iirnotch, sosfiltfilt, tf2sos

ORDER = 4
# name: (type, cutoff frequencies in Hz)
FILTERS = {
    "lowpass": ("lowpass", (4000,)),
    "highpass": ("highpass", (300,)),
    "bandpass": ("bandpass", (300, 3400)),
    "bandstop": ("bandstop", (1000, 2000)),
    "notch": ("notch", (50,)),
}
NOTCH_QUALITY = 30


def apply_filter(signal, sample_rate, kind, cutoffs):
    """Filter forwards and backwards, so the result is not shifted in time."""
    if max(cutoffs) >= sample_rate / 2:
        raise ValueError(f"{kind}: {max(cutoffs)} Hz is too high for a {sample_rate} Hz recording")
    if kind == "notch":
        sections = tf2sos(*iirnotch(cutoffs[0], NOTCH_QUALITY, sample_rate))
    else:
        edges = cutoffs[0] if len(cutoffs) == 1 else cutoffs
        sections = butter(ORDER, edges, btype=kind, fs=sample_rate, output="sos")
    return sosfiltfilt(sections, signal)


def apply_all(signal, sample_rate):
    return {name: apply_filter(signal, sample_rate, *spec) for name, spec in FILTERS.items()}


def load_audio(path):
    """Read a file as mono and scale its peak to 1."""
    signal, sample_rate = sf.read(path, always_2d=True)
    signal = signal.mean(axis=1)
    peak = np.abs(signal).max()
    if peak == 0:
        raise ValueError("The recording is silent")
    return signal / peak, sample_rate


def demo_signal(sample_rate=16000, seconds=2):
    """Mains hum at 50 Hz plus tones at 200, 1500 and 5000 Hz."""
    t = np.arange(sample_rate * seconds) / sample_rate
    signal = sum(np.sin(2 * np.pi * f * t) for f in (50, 200, 1500, 5000))
    return signal / np.abs(signal).max(), sample_rate


def plot_spectra(signal, filtered, sample_rate, path):
    frequencies = np.fft.rfftfreq(len(signal), 1 / sample_rate)
    panels = {"original": signal, **filtered}
    figure, axes = plt.subplots(len(panels), 1, figsize=(10, 11), sharex=True, sharey=True)
    for axis, (name, data) in zip(axes, panels.items()):
        axis.plot(frequencies, np.abs(np.fft.rfft(data)) * 2 / len(data), linewidth=1.4)
        for cutoff in FILTERS.get(name, (None, ()))[1]:
            axis.axvline(cutoff, color="crimson", linestyle="--", linewidth=1)
        axis.set_title(name, loc="left", fontsize=10)
        axis.grid(alpha=0.3)
    axes[-1].set_xscale("symlog", linthresh=100)
    axes[-1].set_xlim(0, sample_rate / 2)
    ticks = [f for f in (0, 50, 100, 300, 1000, 2000, 4000, 8000) if f <= sample_rate / 2]
    axes[-1].set_xticks(ticks, [str(f) for f in ticks])
    axes[-1].set_xlabel("Frequency (Hz). Dashed lines: filter cutoffs")
    figure.supylabel("Amplitude")
    figure.tight_layout()
    figure.savefig(path, dpi=130)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description="Apply five classic filters to a recording.")
    parser.add_argument("audio", nargs="?", help="WAV, FLAC, OGG or MP3 file")
    parser.add_argument("--demo", action="store_true", help="use a generated test signal")
    parser.add_argument("--output", default="output", help="folder for the results")
    args = parser.parse_args()
    if not args.audio and not args.demo:
        parser.error("give an audio file, or use --demo")

    signal, sample_rate = demo_signal() if args.demo else load_audio(args.audio)
    filtered = apply_all(signal, sample_rate)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    for name, data in filtered.items():
        # Filtering can push a few samples slightly above 1, which would clip.
        sf.write(output / f"{name}.wav", data / max(1.0, np.abs(data).max()), sample_rate)
    plot_spectra(signal, filtered, sample_rate, output / "spectra.png")
    print(f"Saved {len(filtered)} recordings and spectra.png to {output}")


if __name__ == "__main__":
    main()
