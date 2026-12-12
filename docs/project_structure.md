# Capture SRM Structure

## Overview

Capture SRM is a PySide6 desktop app. It reads an OpenNetics sensor board over a serial port, plots
each comma-separated value as a live line, and records repeated runs of a gesture. Each recording
is trained into Gaussian mixture models, one set per sensor, and saved as an HDF5 `.ges` file
through the `opennetics` library, which other projects load to recognise the gesture.

## Top-Level Layout

| Path | Purpose |
|---|---|
| `capture_srm/` | The application package |
| `tests/` | pytest suite, run with `make test` |
| `docs/` | Project documentation |
| `.media/` | Images used by the README |
| `Makefile` | `build`, `format`, `test` and `release`, plus `native-setup` for the macOS runner |
| `Dockerfile`, `.devcontainer/` | Dev container CI builds the Linux binary in |
| `.github/` | Shared CI from template-github-ci |
| `.copier-py-answers.yml` | Answers for `copier update` from template-python |

## Runtime Package

| Module | Responsibility |
|---|---|
| `main.py` | Command line, logging, and starting the window with its serial link |
| `serial/talk.py` | `Talk`: opens the port and reads it on a worker thread, passing lines to the window through Qt signals |
| `serial/utils.py` | The ports present on the machine and the supported baud rates |
| `window/window.py` | `GestureTracker`: the main window, live plot, raw readings and recording flow |
| `window/gesture_dialog*.py` | The dialog that collects a gesture's name, repeats, sensors and model parameters; `gesture_dialog_tab3.py` is the start of a Test tab, not yet shown |
| `window/record_inputs.py` | The dialog that starts, stops, discards and restarts each recorded run |
| `window/graphline.py` | One plotted sensor: its readings, colour, legend and editable name |
| `analyse/analyse.py` | Trains the models from the recorded runs on a background thread and writes the `.ges` file |
| `utils/` | Shared styles, data types, Qt helpers and small utilities |
