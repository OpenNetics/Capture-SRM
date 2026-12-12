# window/window.py

# - Imports -----------------------------------------------------------------------------------------

from typing import Any
from datetime import datetime

import pyqtgraph as pg
from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QKeyEvent, QFont
from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QFrame,
    QComboBox,
    QFileDialog,
    QLabel,
    QMessageBox,
    QTextEdit,
    QSlider,
    QLineEdit,
    QHBoxLayout,
    QVBoxLayout,
    QScrollArea,
)
from opennetics.typing import int2d_t
from opennetics.utils.debug import alert

from capture_srm.analyse import analyse_create, analyse_update
from capture_srm.serial import Talk, all_ports, BAUDRATES
from capture_srm.utils.extra import datestring, parse_string_list
from capture_srm.utils.ui import alert_box, spacedh, create_button
from capture_srm.utils.style import (
    APPLICATION_NAME,
    BACKGROUND_COLOR,
    BACKGROUND_HIGHLIGHT_COLOR,
    ACCENT_COLOR,
    WINDOW_SIZE,
    GRAPH_HEIGHT,
    ZOOM_SLIDER_WIDTH,
    RAW_VALUE_BOX_STYLE,
    COMBOBOX_STYLE,
    SCROLL_BAR_STYLE,
    LABEL_BODY_STYLE,
    TEXT_BOX_STYLE,
)
from capture_srm.utils.typing import SensorValues, RecordAction, Tab, sensor_values_t

from .gesture_dialog import GestureDialog
from .record_inputs import RecordInputs
from .graphline import GraphLine
from .checks import check_sources_name
from .training_signal import TrainingSignals


# - Window Class ------------------------------------------------------------------------------------


# GestureTracker: main application widget that manages UI, plotting and gesture workflows.
class GestureTracker(QWidget):
    # Initialise the main window, state variables and build UI components.
    def __init__(self, talk: Talk) -> None:
        super().__init__()

        # ========================================
        # window properties
        # ========================================
        self.setWindowTitle(APPLICATION_NAME)
        self.resize(WINDOW_SIZE["width"], WINDOW_SIZE["height"])
        self.setStyleSheet(f"background-color: {BACKGROUND_COLOR};")

        # ========================================
        # master Layout
        # ========================================
        self._layout: QVBoxLayout = QVBoxLayout()
        self.setLayout(self._layout)

        # ========================================
        # class vars with their init values
        # ========================================
        self._graphlines: list[GraphLine] = []
        self._counter: list[float] = [0]
        self._toggle_recent: int = 0
        self._freeze: bool = False
        self._print_time = True

        # ========================================
        # class vars with their init values
        # ========================================
        self._talk = talk
        self._talk.signals.line_received.connect(self._add_data)
        self._talk.signals.single_received.connect(self._add_to_raw)
        self._talk.signals.disconnected.connect(self._link_lost)

        self._training = TrainingSignals()
        self._training.finished.connect(self._training_done)

        # ========================================
        # initialise the system
        # ========================================
        self._init_header()
        self._init_graph_plot()
        self._init_graph_footer()
        self._init_raw_data()
        self._init_serial_writer()

    # - Private: Initialise Components --------------------------------------------------------------

    # Build the top button row and attach callbacks.
    def _init_header(self) -> None:
        header_layout = QHBoxLayout()

        # ========================================
        # top-left buttons
        # ========================================
        self._gesture_button = create_button(
            "Gesture", "Play with gesture files [g]", self._button_gesture
        )
        header_layout.addWidget(self._gesture_button)

        self._save_button = create_button(
            "Save", "Save read data in text file [s]", self._button_save
        )
        header_layout.addWidget(self._save_button)

        # ========================================
        # whitespace dividing left-right regions
        # ========================================
        spacedh(header_layout)

        # ========================================
        # view slider
        # ========================================
        zoom_label = QLabel("Zoom")
        zoom_label.setStyleSheet(LABEL_BODY_STYLE)
        header_layout.addWidget(zoom_label)

        self._zoom_slider = QSlider(Qt.Orientation.Horizontal, self)
        self._zoom_slider.setRange(0, 20)
        self._zoom_slider.setTickInterval(5)
        self._zoom_slider.setValue(0)
        self._zoom_slider.setMaximumWidth(ZOOM_SLIDER_WIDTH)
        self._zoom_slider.setToolTip(" [All] ")
        self._zoom_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        header_layout.addWidget(self._zoom_slider)

        # update label only for allowed values
        self._zoom_slider.valueChanged.connect(self._zoom_value)

        # ========================================
        # top-right buttons
        # ========================================
        self._freeze_button = create_button(
            "Freeze", "Toggle freezing live plot [space]", self._button_freeze
        )
        header_layout.addWidget(self._freeze_button)

        self._clear_button = create_button(
            "Clear", "Clear all read data [esc]", self._button_clear_data
        )
        header_layout.addWidget(self._clear_button)

        # to the layout
        self._layout.addLayout(header_layout)

    # Create and configure the plot widget used for realtime graphs.
    def _init_graph_plot(self) -> None:
        self._plot_widget = pg.PlotWidget()
        self._plot_widget.setBackground(BACKGROUND_COLOR)
        self._plot_widget.setDefaultPadding(0)
        self._layout.addWidget(self._plot_widget)
        self._plot_widget.setFixedHeight(GRAPH_HEIGHT)

        self._plot_widget.showGrid(x=True, y=True)
        self._plot_widget.setMouseEnabled(False, False)

    # Create footer area containing legends and connection/baud selectors.
    def _init_graph_footer(self) -> None:
        self._legend_layout = QHBoxLayout()  # graph legends are added to this layout
        self._layout.addLayout(self._legend_layout)

        # ========================================
        # port list
        # ========================================
        self._connection_list = QComboBox()
        self._connection_list.addItems(["<SELECT>"])
        self._connection_list.setToolTip("Select Connection Port")
        self._connection_list.setStyleSheet(COMBOBOX_STYLE)
        self._legend_layout.addWidget(self._connection_list)

        # refresh port list everytime the list is clicked
        def _dynamic_port_list(event):
            self._connection_list.clear()  # remove old values
            self._connection_list.addItems(["<SELECT>"] + all_ports())
            QComboBox.mousePressEvent(self._connection_list, event)

        self._connection_list.mousePressEvent = lambda event: _dynamic_port_list(event)

        # resize component to fit text size
        def _dynamic_port_select(option: str):
            width = 150 + len(option) * 1.5
            self._connection_list.setStyleSheet(COMBOBOX_STYLE + f"QComboBox {{width: {width}px;}}")
            if option not in ["", "<SELECT>", self._talk.port]:
                self._clear_button.click()  # clear existing data when switching source
                self._talk.port = option

        self._connection_list.currentTextChanged.connect(_dynamic_port_select)

        # ========================================
        # baud rate list
        # ========================================
        self._baud_rate_list = QComboBox()
        self._baud_rate_list.addItems(BAUDRATES)
        self._baud_rate_list.setToolTip("Select Baud Rate")
        self._baud_rate_list.setCurrentText("115200")
        self._baud_rate_list.setStyleSheet(COMBOBOX_STYLE)
        self._legend_layout.addWidget(self._baud_rate_list)

        def _set_baudrate(value: str):
            self._talk.baudrate = value

        self._baud_rate_list.currentTextChanged.connect(_set_baudrate)
        _set_baudrate(self._baud_rate_list.currentText())

        spacedh(self._legend_layout)

    # Scrollable raw data text area for incoming sensor values.
    def _init_raw_data(self) -> None:
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setFrameStyle(QFrame.NoFrame)
        self._scroll_area.setStyleSheet(SCROLL_BAR_STYLE)

        self._scroll_area_content = QWidget()
        self._scroll_area_layout = QVBoxLayout(self._scroll_area_content)

        self._data_display = QTextEdit()
        self._data_display.setStyleSheet(RAW_VALUE_BOX_STYLE)
        self._data_display.setReadOnly(True)

        monospaced_font = QFont("Courier New", 15)
        self._data_display.setFont(monospaced_font)

        self._scroll_area_layout.addWidget(self._data_display)
        self._scroll_area.setWidget(self._scroll_area_content)

        self._layout.addWidget(self._scroll_area)

    # Text box to write serial data
    def _init_serial_writer(self) -> None:
        serial_write = QLineEdit()
        serial_write.setPlaceholderText("Serial Write")
        serial_write.setToolTip("Enable/Disable different components based on return commands")
        serial_write.setStyleSheet(TEXT_BOX_STYLE + "margin: 0 12%;")
        self._layout.addWidget(serial_write)

        def handle_return_pressed():
            self._append_timed_data(
                f'<span style="color: {ACCENT_COLOR};">{serial_write.text()}</span>'
            )
            serial_write.clear()  # clear the QLineEdit

        serial_write.returnPressed.connect(handle_return_pressed)

    # - Private Methods -----------------------------------------------------------------------------

    # Update the plot from graphlines unless the UI is frozen.
    def _update_plot(self) -> None:
        if self._freeze:
            return  # don't update graph if freeze is active

        self._plot_widget.clear()  # clear old plots

        for line in self._graphlines:
            if line.hidden:
                continue

            sliced_line = pg.PlotDataItem(
                x=self._counter[self._toggle_recent :],
                y=line.reading(self._toggle_recent),
                pen=pg.mkPen(color=line.color(), width=2),
            )

            self._plot_widget.addItem(sliced_line)

    # Add data to the raw data box with current time
    def _append_timed_data(self, data: Any = "") -> None:
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]  # slice to get milliseconds

        self._data_display.append(
            f'<span style="color: {ACCENT_COLOR};">{timestamp}</span>  {data}'
        )

    # Record control callback implementing start/stop/discard/restart semantics.
    def _record_data(self, action: RecordAction) -> None:
        # create a new timestamp- add start point
        if action == RecordAction.START:
            self._records_stamps.append([len(self._counter)])
            self._plot_widget.setBackground(BACKGROUND_HIGHLIGHT_COLOR)

        # add end point for last created timestamp
        elif action == RecordAction.STOP:
            self._records_stamps[-1].append(len(self._counter))
            self._plot_widget.setBackground(BACKGROUND_COLOR)

        # delete the last timestamp
        elif action == RecordAction.DISCARD:
            self._records_stamps.pop()
            self._plot_widget.setBackground(BACKGROUND_COLOR)

        # reset the start point for the current timestamp to current counter value
        elif action == RecordAction.RESTART:
            self._records_stamps[-1][0] = len(self._counter)

        # empty the record, clear all timestamps
        else:  # == RecordAction.TERMINATE
            self._records_stamps = []
            self._plot_widget.setBackground(BACKGROUND_COLOR)

    # - Button Actions ------------------------------------------------------------------------------

    def _zoom_value(self, value: int):
        value *= 5
        label = " [All] " if value == 0 else f" Viewing latest {value} "
        self._zoom_slider.setToolTip(label)
        self._toggle_recent = 0 - value

    # Clear all recorded data and reset view state.
    def _button_clear_data(self) -> None:
        self._counter = [0]
        self._toggle_recent = 0

        for line in self._graphlines:
            line.reset_reading()

        self._data_display.clear()
        self._update_plot()

    # Toggle freezing of live plotting (pause/resume visuals).
    def _button_freeze(self) -> None:
        self._freeze = not self._freeze
        self._freeze_button.setText("Unfreeze" if self._freeze else "Freeze")
        self._update_plot()

    # Open a file dialog and save the raw text of incoming data to disk.
    def _button_save(self) -> None:
        # Open file dialog to select save location
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save File",
            datestring(),
            "Text Files (*.txt);;All Files (*)",
            options=QFileDialog.Options(),
        )

        if file_path:
            with open(file_path, "w") as file:
                file.write(self._data_display.toPlainText())

            msg_box = QMessageBox(self)
            msg_box.setIcon(QMessageBox.NoIcon)
            msg_box.setWindowTitle("Success")
            msg_box.setText("File saved successfully!")
            msg_box.exec_()

    # Launch gesture dialog, handle recording flow and hand over data to analyser.
    def _button_gesture(self) -> None:
        # ========================================
        # sensor/source names
        # ========================================
        # get all the set names from the graph footer EditLabels
        source_names: tuple[str, ...] = tuple([source.text for source in self._graphlines])

        # ensure all sensors have unique names
        if not check_sources_name(source_names):
            return

        # ========================================
        # pop the gesture dialog window
        # ========================================
        # pop the window
        dialog = GestureDialog(source_names)
        if dialog.exec() != QDialog.Accepted:
            return  # return if the window was cancelled or just exited without okay signal

        # input values entered in the window, retrieve them
        dialog_return = dialog.get_inputs()
        if not dialog_return:
            return  # return if the values were None: happens when invalid values are entered

        # ========================================
        # parse retrieved values depending on the tab it was returned from
        # ========================================
        tab, dialog_inputs = dialog_return

        # analyse_update saves nothing yet, so recording for it would throw the runs away
        if tab == Tab.UPDATE:
            alert_box(
                "Not Supported",
                "Updating an existing gesture file is not supported yet. "
                "Record it as a new gesture instead.",
            )
            return

        analyse_method = analyse_create if tab == Tab.CREATE else analyse_update
        # .get_inputs() returns None when tab isnt Tab.CREATE or Tab.UPDATE anyways

        # ========================================
        # pop the gesture record window
        # ========================================
        # start blank recording session
        self._records_stamps: int2d_t = []

        # repeats = how many readings to read
        # self._record_data = method to handle data record. it accepts RecordAction.x enums args
        inputs = RecordInputs(dialog_inputs.repeats, self._record_data)

        if inputs.exec() != QDialog.Accepted:
            self._record_data(RecordAction.TERMINATE)  # if a record was created, close & clear it
            return  # exit if pressed cancel on the record prompt

        # ========================================
        # get sensor values and timestamps for the sessions recorded
        # ========================================

        # Basically, the RecordInputs window stores timestamps for when to start and stop recordings
        # start/stop/cancel/discard/restart all that is handled by self._record_data() method.
        #
        # At this stage of the code, we have self._records_stamps which is 2d-int array with start
        # and stop timestamps. the following code-block uses that to slice highlighted data from the
        # time (self._counter) and reading (self._graphlines) lists.
        #
        # self._graphlines is a list of all sources/sensors, here, each individual that's selected
        # is processed and selected data is stored in a sensor_values_t list.

        analyse_data: sensor_values_t = []
        for i, source in enumerate(dialog_inputs.source_ids):
            source_info: SensorValues = SensorValues(dialog_inputs.file_sources[i])

            for start, end in self._records_stamps:
                source_info.AddValues(
                    self._counter[start:end], self._graphlines[source].reading(start, end)
                )

            analyse_data.append(source_info)

        analyse_method(
            dialog_inputs.filename,
            analyse_data,
            dialog_inputs.parameters,
            self._training.finished.emit,
        )

    # - Add data ------------------------------------------------------------------------------------

    # Append new sensor values to internal buffers and create graph lines as needed.
    @Slot(str)
    def _add_data(self, values_str: str) -> None:
        self._counter.append(self._counter[-1] + 1)

        values = parse_string_list(values_str)

        # clear old data and add new lines
        for i, value in enumerate(values):
            # only plot data if values are numeric
            if not (isinstance(value, float) or isinstance(value, int)):
                continue

            # ========================================
            # create new graphline
            # ========================================
            if i >= len(self._graphlines):
                # ========================================
                # draw the line
                # ========================================
                new_line: GraphLine = GraphLine(
                    reading=[value] * len(self._counter), title=f"source{i + 1}"
                )

                self._graphlines.append(new_line)

                # ========================================
                # draw legend
                # ========================================
                h_layout = QHBoxLayout()
                h_layout.addWidget(new_line.legend)
                h_layout.addWidget(new_line.title)

                self._legend_layout.addLayout(h_layout)

            # ========================================
            # update existing line
            # ========================================
            else:
                graphline: GraphLine = self._graphlines[i]
                graphline.add_reading(value)

        self._update_plot()

    @Slot(str)
    def _add_to_raw(self, data: str):
        if self._print_time:
            self._append_timed_data()

        if data == "\r":
            self._print_time = True
        else:
            self._print_time = False
            self._data_display.insertPlainText(data)

    # Tell the user whether the gesture they recorded was saved.
    @Slot(str, str)
    def _training_done(self, name: str, error: str) -> None:
        if error:
            alert_box("Gesture Not Saved", f"{name} was not saved: {error}")
            return

        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.NoIcon)
        msg_box.setWindowTitle("Gesture Saved")
        msg_box.setText(f"Saved {name}")
        msg_box.exec()

    # Tell the user the board went away and clear the port so it can be picked again.
    @Slot(str)
    def _link_lost(self, reason: str) -> None:
        self._connection_list.setCurrentIndex(0)
        alert_box("Disconnected", f"Lost the connection to the board: {reason}")

    # - Keyboard Shortcut Override ------------------------------------------------------------------

    # Map keyboard events to the corresponding toolbar button actions.
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_G:
            self._gesture_button.click()

        elif event.key() == Qt.Key_Space:
            self._freeze_button.click()

        elif event.key() == Qt.Key_S:
            self._save_button.click()

        elif event.key() == Qt.Key_Escape:
            self._clear_button.click()

        elif event.key() in [Qt.Key_Plus, Qt.Key_Equal]:
            value = self._zoom_slider.value()
            if value != 20:
                self._zoom_slider.setValue(value + 1)

        elif event.key() in [Qt.Key_Underscore, Qt.Key_Minus]:
            value = self._zoom_slider.value()
            if value != 0:
                self._zoom_slider.setValue(value - 1)

        else:
            super().keyPressEvent(event)
