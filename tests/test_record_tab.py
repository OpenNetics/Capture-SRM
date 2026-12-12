"""
Copyright (c) 2025 Apache-2.0 license

@file
@author Utkarsh Ranjan
@brief  Tests for the Record tab of the gesture dialog
"""

import pytest


@pytest.fixture
def asked(qapp, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    questions = []

    def answer(*args):
        questions.append(args[2])
        return QMessageBox.No

    monkeypatch.setattr(QMessageBox, "question", answer)
    return questions


@pytest.fixture
def record_tab(qapp):
    from capture_srm.window.gesture_dialog import GestureDialog

    dialog = GestureDialog(("source1",))
    dialog.tab1._repeats_input.setText("3")
    dialog.tab1._params_labels["source1"].checkbox.setChecked(True)
    return dialog.tab1


def test_a_new_file_is_not_asked_about(asked, record_tab, tmp_path):
    record_tab._gesture_file.setText(str(tmp_path / "swipe.ges"))
    record_tab._finish()

    assert asked == []
    assert record_tab.get_inputs().filename == str(tmp_path / "swipe.ges")


def test_a_typed_existing_file_is_kept_when_declined(asked, record_tab, tmp_path):
    existing = tmp_path / "swipe.ges"
    existing.write_bytes(b"recorded")

    record_tab._gesture_file.setText(str(existing))
    record_tab._finish()

    assert len(asked) == 1
    assert record_tab.get_inputs() is None
    assert existing.read_bytes() == b"recorded"


def test_a_file_confirmed_in_the_save_dialog_is_not_asked_twice(asked, record_tab, tmp_path):
    existing = tmp_path / "swipe.ges"
    existing.write_bytes(b"recorded")

    record_tab._gesture_file.setText(str(existing))
    record_tab._replace_confirmed = str(existing)
    record_tab._finish()

    assert asked == []
    assert record_tab.get_inputs() is not None


def test_a_replace_agreed_to_is_not_asked_again(qapp, record_tab, monkeypatch, tmp_path):
    import capture_srm.window.checks as checks
    from PySide6.QtWidgets import QMessageBox

    questions = []
    monkeypatch.setattr(
        QMessageBox, "question", lambda *args: questions.append(args) or QMessageBox.Yes
    )
    monkeypatch.setattr(checks, "alert_box", lambda title, message: None)
    existing = tmp_path / "swipe.ges"
    existing.write_bytes(b"recorded")
    record_tab._gesture_file.setText(str(existing))

    record_tab._repeats_input.setText("none")
    record_tab._finish()
    record_tab._repeats_input.setText("3")
    record_tab._finish()

    assert len(questions) == 1
    assert record_tab.get_inputs() is not None


def test_an_empty_name_is_refused(asked, record_tab, monkeypatch):
    import capture_srm.window.checks as checks

    errors = []
    monkeypatch.setattr(checks, "alert_box", lambda title, message: errors.append(message))

    record_tab._gesture_file.setText("  ")
    record_tab._finish()

    assert errors == ["Gesture Name: Missing title."]
    assert record_tab.get_inputs() is None


def test_recording_with_no_sensor_ticked_is_refused(asked, record_tab, monkeypatch, tmp_path):
    import capture_srm.window.gesture_dialog_tab1 as tab1

    errors = []
    monkeypatch.setattr(tab1, "alert_box", lambda title, message: errors.append(message))
    record_tab._params_labels["source1"].checkbox.setChecked(False)
    record_tab._gesture_file.setText(str(tmp_path / "swipe.ges"))

    record_tab._finish()

    assert errors == ["Select Sensors: Tick at least one sensor to record."]
    assert record_tab.get_inputs() is None


@pytest.mark.parametrize("random_state, accepted", [("1", False), ("2", True)])
def test_random_state_must_be_one_opennetics_accepts(
    asked, qapp, monkeypatch, tmp_path, random_state, accepted
):
    import capture_srm.window.checks as checks
    from capture_srm.window.gesture_dialog import GestureDialog

    monkeypatch.setattr(checks, "alert_box", lambda title, message: None)
    tab = GestureDialog(("source1",)).tab1
    tab._gesture_file.setText(str(tmp_path / "swipe.ges"))
    tab._repeats_input.setText("3")
    tab._params_labels["source1"].checkbox.setChecked(True)
    tab._params_labels["source1"].random_state._text_input.setText(random_state)

    tab._finish()

    assert (tab.get_inputs() is not None) == accepted
