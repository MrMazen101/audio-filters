# Audio Filters

![tests](https://github.com/MrMazen101/audio-filters/actions/workflows/tests.yml/badge.svg)

Applies five classic digital filters to a recording and compares the frequencies before and after. Use the app
to try them and listen, or the command line to save every result as a WAV file.

![Trying each filter in the app](docs/demo.gif)

![Spectrum of a test signal after each filter](docs/spectra.png)

The test signal has tones at 50, 200, 1500 and 5000 Hz. Each filter removes the tones outside its range.

| Filter | Cutoff | Typical use |
|---|---|---|
| Lowpass | 4000 Hz | Reduce hiss |
| Highpass | 300 Hz | Reduce rumble |
| Bandpass | 300 to 3400 Hz | Telephone speech range |
| Bandstop | 1000 to 2000 Hz | Remove a frequency range |
| Notch | 50 Hz | Remove mains hum |

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py                    # the app
python audio_filters.py recording.wav   # every filter at once
python audio_filters.py --demo          # no recording needed
```

The command line results are saved in `output/`. To change the cutoffs, edit `FILTERS` in `audio_filters.py`.

## How it works

The first four are 4th-order Butterworth filters. Each filter runs forwards and then backwards over the
signal, so the result is not delayed. This also doubles the attenuation.

## Tests

```bash
pip install pytest
pytest
```

The tests filter pure tones and check that the right ones are kept and removed.
