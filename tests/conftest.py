"""
Copyright (c) 2025 Apache-2.0 license

@file
@author Utkarsh Ranjan
@brief  Shared fixtures for the tests
"""

import pytest


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])
