"""
Copyright (c) 2025 Apache-2.0 license

@file
@author Utkarsh Ranjan
@brief  Tests for the recording dialog's run counting
"""

import pytest

from capture_srm.utils.typing import RecordAction


@pytest.fixture
def dialog(qapp):
    from capture_srm.window.record_inputs import RecordInputs

    actions = []
    window = RecordInputs(2, actions.append)
    window.actions = actions
    return window


def press(dialog, button: str) -> None:
    {"start": dialog._start_stop_button, "cancel": dialog._cancel_button}[button].click()


def test_discarding_a_run_keeps_the_session_open(dialog):
    press(dialog, "start")
    press(dialog, "start")
    press(dialog, "cancel")

    assert dialog.actions == [RecordAction.START, RecordAction.STOP, RecordAction.DISCARD]
    assert dialog.result() == 0
    assert dialog._start_stop_button.text() == "Start"
    assert dialog._cancel_button.text() == "Cancel"


def test_discarding_the_last_run_records_it_again(dialog):
    for _ in range(4):
        press(dialog, "start")
    assert dialog._start_stop_button.text() == "Continue"

    press(dialog, "cancel")
    press(dialog, "start")

    assert dialog._text_label.text() == "Recording: 2 of 2"


def test_continue_accepts_once_every_run_is_recorded(dialog):
    for _ in range(4):
        press(dialog, "start")
    press(dialog, "start")

    assert dialog.result() == 1
    assert dialog.actions.count(RecordAction.STOP) == 2


def test_cancel_before_recording_ends_the_session(dialog):
    press(dialog, "cancel")

    assert dialog.actions == [RecordAction.TERMINATE]
    assert dialog.result() == 0
