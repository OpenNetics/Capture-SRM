"""
Copyright (c) 2025 Apache-2.0 license

@file
@author Utkarsh Ranjan
@brief  Tests for the command-line options
"""

import logging
from importlib.metadata import version

import pytest

from capture_srm.main import _build_parser, _resolve_log_level


def test_logs_at_info_by_default():
    args = _build_parser("app").parse_args([])
    assert _resolve_log_level(args) == logging.INFO


def test_double_verbose_logs_at_debug():
    args = _build_parser("app").parse_args(["-vv"])
    assert _resolve_log_level(args) == logging.DEBUG


def test_quiet_logs_warnings_only():
    args = _build_parser("app").parse_args(["-q"])
    assert _resolve_log_level(args) == logging.WARN


def test_version_prints_the_name_and_the_package_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        _build_parser("app").parse_args(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"capture-srm {version('capture-srm')}\n"
