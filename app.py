import io

import altair as alt
import numpy as np
import pandas as pd
import soundfile as sf
import streamlit as st

from audio_filters import FILTERS, apply_filter, demo_signal, load_audio

USES = {
    "lowpass": "Keeps low sounds. Reduces hiss.",
    "highpass": "Keeps high sounds. Reduces rumble.",
    "bandpass": "Keeps a range, like a telephone call.",
    "bandstop": "Removes a range and keeps the rest.",
    "notch": "Removes one frequency, such as 50 Hz mains hum.",
}
LIMIT = 30  # seconds


def spectrum(signal, sample_rate, name, bins=400):
    """Return the loudest amplitude in each of a few hundred frequency bands, so the chart stays fast."""
    amplitude = np.abs(np.fft.rfft(signal)) * 2 / len(signal)
    frequency = np.fft.rfftfreq(len(signal), 1 / sample_rate)
    edges = np.geomspace(20, sample_rate / 2, bins + 1)
    band = np.digitize(frequency, edges)
    inside = (band > 0) & (band <= bins)
    loudest = pd.Series(amplitude[inside]).groupby(band[inside]).max()
    return pd.DataFrame({"Frequency (Hz)": edges[loudest.index - 1], "Amplitude": loudest.values, "Sound": name})


def wav(signal, sample_rate):
    buffer = io.BytesIO()
    sf.write(buffer, signal / max(1.0, np.abs(signal).max()), sample_rate, format="WAV")
    return buffer.getvalue()


st.set_page_config(page_title="Audio Filters", page_icon="🎧", layout="wide")
st.title("🎧 Audio Filters")
st.write("Pick a filter, compare the frequencies before and after, and listen to the result.")

upload = st.sidebar.file_uploader("Your recording", type=["wav", "flac", "ogg", "mp3"])
if upload:
    try:
        signal, sample_rate = load_audio(upload)
    except (ValueError, sf.LibsndfileError) as problem:
        st.error(f"This recording cannot be used: {problem}")
        st.stop()
    signal = signal[:LIMIT * sample_rate]
    st.sidebar.caption(f"Only the first {LIMIT} seconds are used.")
else:
    signal, sample_rate = demo_signal()
    st.sidebar.caption("Until you add one, the app uses a test sound with tones at 50, 200, 1500 and 5000 Hz.")

name = st.radio("Filter", list(FILTERS), horizontal=True, format_func=str.capitalize)
kind, cutoffs = FILTERS[name]
highest = sample_rate // 2 - 1
if len(cutoffs) == 1:
    cutoffs = (st.slider("Cutoff (Hz)", 20, highest, min(cutoffs[0], highest), 10, key=name),)
else:
    cutoffs = st.slider("Range (Hz)", 20, highest, tuple(min(c, highest) for c in cutoffs), 10, key=name)
    if cutoffs[0] == cutoffs[1]:
        st.warning("Choose two different frequencies.")
        st.stop()
st.caption(USES[name])

filtered = apply_filter(signal, sample_rate, kind, cutoffs)
curves = pd.concat([spectrum(signal, sample_rate, "Before"), spectrum(filtered, sample_rate, "After")])
lines = alt.Chart(curves).mark_line().encode(
    x=alt.X("Frequency (Hz):Q", scale=alt.Scale(type="log", domain=[20, sample_rate / 2])),
    y="Amplitude:Q",
    color=alt.Color("Sound:N", sort=["Before", "After"], title=None,
                    scale=alt.Scale(domain=["Before", "After"], range=["#cbd5e1", "#2563eb"])),
)
marks = alt.Chart(pd.DataFrame({"cutoff": cutoffs})).mark_rule(color="crimson", strokeDash=[6, 4]).encode(
    x=alt.X("cutoff:Q", title="Frequency (Hz)"))
st.altair_chart((lines + marks).properties(height=330), use_container_width=True)
st.caption("Dashed lines are the cutoffs.")

before, after = st.columns(2)
before.write("Before")
before.audio(wav(signal, sample_rate), format="audio/wav")
after.write("After")
after.audio(wav(filtered, sample_rate), format="audio/wav")
