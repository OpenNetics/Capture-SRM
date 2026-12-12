# window/training_signal.py

# - Imports -----------------------------------------------------------------------------------------

from PySide6.QtCore import QObject, Signal


# - TrainingSignals Class ---------------------------------------------------------------------------


# Carries the training thread's result back to the window: the gesture's path and the error, if any.
class TrainingSignals(QObject):
    finished = Signal(str, str)
