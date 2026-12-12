"""
Copyright (c) 2025 Apache-2.0 license

@file
@author Utkarsh Ranjan
@brief  Tests for the serial link, run against a pseudo-terminal standing in for the board
"""

import os
import sys
import time

import pytest

from capture_srm.serial import Talk

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")


@pytest.fixture
def board():
    controller, device = os.openpty()
    yield controller, os.ttyname(device)
    os.close(device)
    try:
        os.close(controller)
    except OSError:
        pass


# the reader signals across threads, so the Qt event loop has to run for the test to hear it
def wait_for(qapp, condition, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        qapp.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return False


def connect(port: str) -> tuple[Talk, list[str], list[str]]:
    talk = Talk()
    lines: list[str] = []
    lost: list[str] = []

    talk.signals.line_received.connect(lines.append)
    talk.signals.disconnected.connect(lost.append)
    talk._port = port
    talk.start()
    return talk, lines, lost


def test_reads_lines_from_the_board(qapp, board):
    controller, port = board
    talk, lines, lost = connect(port)

    os.write(controller, b"1.5,2,3\r\n")
    assert wait_for(qapp, lambda: lines)
    talk.stop()

    assert lines == ["1.5,2,3"]
    assert lost == []


def test_unplugging_the_board_ends_the_link(qapp, board):
    controller, port = board
    talk, lines, lost = connect(port)

    os.write(controller, b"1,2\n")
    assert wait_for(qapp, lambda: lines)
    os.close(controller)

    assert wait_for(qapp, lambda: lost)
    talk._thread.join(timeout=3)
    assert not talk._thread.is_alive()
    assert len(lost) == 1
    assert talk.port == ""


def test_stopping_the_link_is_not_reported_as_a_disconnect(qapp, board):
    _, port = board
    talk, _, lost = connect(port)

    talk.stop()

    assert not talk._thread.is_alive()
    assert not wait_for(qapp, lambda: lost, timeout=0.5)
