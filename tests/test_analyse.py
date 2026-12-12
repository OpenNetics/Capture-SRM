"""
Copyright (c) 2025 Apache-2.0 license

@file
@author Utkarsh Ranjan
@brief  Tests for training recorded runs into a .ges file
"""

import h5py
import numpy as np

from capture_srm.analyse.analyse import _single_thread_create
from capture_srm.utils.typing import ModelParameters, SensorValues


def recorded_runs(label: str, runs: int, samples: int) -> SensorValues:
    rng = np.random.default_rng(7)
    sensor = SensorValues(label)
    for _ in range(runs):
        counter = list(range(samples))
        sensor.AddValues(counter, list(np.sin(counter) + rng.normal(0, 0.1, samples)))
    return sensor


# read with h5py rather than opennetics, whose reader shares one model list between every sensor
def saved_models(path) -> dict[str, int]:
    with h5py.File(path, "r") as f:
        return {
            name: sum(key.startswith("model_") for key in group)
            for name, group in f.items()
            if isinstance(group, h5py.Group)
        }


def test_trains_and_saves_a_readable_gesture(tmp_path):
    target = tmp_path / "swipe.ges"

    results = []

    _single_thread_create(
        str(target),
        [recorded_runs("source1", 3, 40)],
        (ModelParameters(),),
        lambda *result: results.append(result),
    )

    assert results == [(str(target), "")]

    assert list(tmp_path.iterdir()) == [target]
    assert saved_models(target) == {"source1": 3}


def test_a_failed_training_keeps_the_old_file(tmp_path):
    target = tmp_path / "swipe.ges"
    target.write_bytes(b"recorded earlier")
    too_many_components = ModelParameters(n_components=50)

    results = []

    _single_thread_create(
        str(target),
        [recorded_runs("source1", 2, 10)],
        (too_many_components,),
        lambda *result: results.append(result),
    )

    assert len(results) == 1 and results[0][1] != ""

    assert target.read_bytes() == b"recorded earlier"
    assert list(tmp_path.iterdir()) == [target]


def test_each_sensor_keeps_only_its_own_models(tmp_path):
    first = tmp_path / "first.ges"
    second = tmp_path / "second.ges"
    params = (ModelParameters(), ModelParameters())

    two_sensors = [recorded_runs("source1", 3, 40), recorded_runs("source2", 2, 40)]

    _single_thread_create(str(first), two_sensors, params, lambda *result: None)
    _single_thread_create(
        str(second), [recorded_runs("source1", 4, 40)], params[:1], lambda *result: None
    )

    assert saved_models(first) == {"source1": 3, "source2": 2}
    assert saved_models(second) == {"source1": 4}
