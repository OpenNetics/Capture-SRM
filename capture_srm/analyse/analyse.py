# analyse/analyse.py

# - Imports -----------------------------------------------------------------------------------------

import logging
import os
from threading import Thread
from typing import Callable

import numpy as np
from numpy.typing import NDArray
from sklearn.mixture import GaussianMixture
from opennetics.file import GestureFile
from opennetics.typing import SensorData, float3d_t

from capture_srm.utils.typing import model_parameters_t, sensor_values_t

LOG = logging.getLogger(__name__)

# called from the training thread with the gesture's path and the error, empty when it was saved
on_done_t = Callable[[str, str], None]

# - Private Methods ---------------------------------------------------------------------------------


def _create_model(data: float3d_t, random_state: int, n_components: int) -> list[GaussianMixture]:
    # creates a numpy list of arrays from the data iterable of only non-empty arrays
    train_traces: list[NDArray[np.float64]] = [np.array(t) for t in data if len(t) > 0]

    # create models
    gmm_models: list[GaussianMixture] = []
    for trace in train_traces:
        gmm = GaussianMixture(n_components=n_components, random_state=random_state)
        gmm.fit(trace)
        gmm_models.append(gmm)

    return gmm_models


def _single_thread_create(
    name: str, readings: sensor_values_t, mp: model_parameters_t, on_done: on_done_t
) -> None:
    # written beside the target and moved over it at the end, so a failure leaves any old file intact
    partial = name + ".part"
    gesture_file: GestureFile = GestureFile(partial)

    try:
        for i, r in enumerate(readings):
            model = _create_model(r.values, mp[i].random_state, mp[i].n_components)

            # opennetics' SensorData.models is one list shared by every instance, so give each its own
            sensor = gesture_file.gesture_data.setdefault(r.label, SensorData())
            sensor.models = []
            gesture_file.append_reading(r.label, model)
            gesture_file.set_parameters(
                label=r.label,
                n_components=mp[i].n_components,
                random_state=mp[i].random_state,
                threshold=mp[i].threshold,
            )

        if not (gesture_file.create() and gesture_file.write()):
            raise OSError(f"could not write {partial}")

        os.replace(partial, name)

    except Exception as error:
        LOG.exception("Gesture '%s' was not saved", name)
        if os.path.exists(partial):
            os.remove(partial)
        on_done(name, str(error) or type(error).__name__)
        return

    LOG.info("Gesture '%s' analysis complete.", name)
    on_done(name, "")


def _single_thread_update(
    name: str, readings: sensor_values_t, mp: model_parameters_t, on_done: on_done_t
) -> None:
    pass


# - Public Methods ----------------------------------------------------------------------------------


# Analyse data and create a new file with it.
def analyse_create(
    name: str, readings: sensor_values_t, mp: model_parameters_t, on_done: on_done_t
) -> None:
    single_thread = Thread(target=_single_thread_create, args=(name, readings, mp, on_done))
    single_thread.start()


# Analyse data and write it to an existing file.
def analyse_update(
    name: str, readings: sensor_values_t, mp: model_parameters_t, on_done: on_done_t
) -> None:
    single_thread = Thread(target=_single_thread_update, args=(name, readings, mp, on_done))
    single_thread.start()
