"""
Copyright (c) 2025 Apache-2.0 license

@file
@author Utkarsh Ranjan
@brief  Tests for what the main window does with the gesture dialog's answer
"""

import pytest

from capture_srm.utils.typing import GestureInput, ModelParameters, Tab


@pytest.fixture
def window(qapp, monkeypatch):
    import capture_srm.window.window as window_module
    from capture_srm.serial import Talk

    shown = []
    recordings = []

    class AnsweredDialog:
        answer = None

        def __init__(self, names):
            pass

        def exec(self):
            return window_module.QDialog.Accepted

        def get_inputs(self):
            return AnsweredDialog.answer

    class RecordingStarted(Exception):
        pass

    def record(*args):
        recordings.append(args)
        raise RecordingStarted

    monkeypatch.setattr(window_module, "GestureDialog", AnsweredDialog)
    monkeypatch.setattr(window_module, "RecordInputs", record)
    monkeypatch.setattr(window_module, "alert_box", lambda title, message: shown.append(title))

    tracker = window_module.GestureTracker(Talk())
    tracker.answer_with = lambda answer: setattr(AnsweredDialog, "answer", answer)
    tracker.shown = shown
    tracker.recordings = recordings
    tracker.RecordingStarted = RecordingStarted
    return tracker


def inputs() -> GestureInput:
    return GestureInput("swipe.ges", 3, (0,), (ModelParameters(),), ("source1",))


def test_update_is_turned_away_before_recording(window):
    window.answer_with((Tab.UPDATE, inputs()))
    window._button_gesture()

    assert window.shown == ["Not Supported"]
    assert window.recordings == []


def test_create_goes_on_to_record(window):
    window.answer_with((Tab.CREATE, inputs()))

    with pytest.raises(window.RecordingStarted):
        window._button_gesture()
    assert window.recordings


def test_a_failed_training_is_shown_in_the_window(qapp, window):
    window._training.finished.emit("swipe.ges", "n_components=50 must be <= n_samples=10")
    qapp.processEvents()

    assert window.shown == ["Gesture Not Saved"]
