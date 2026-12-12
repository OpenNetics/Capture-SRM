# Capture SRM

Gesture Tracker, a desktop app that extends OpenNetics. It reads an OpenNetics sensor board over
serial, plots each reading live and turns recorded gestures into `.ges` gesture files: machine
learning models that other projects load for gesture recognition.

![App Window](.media/window.png)

### Key Features

- **Real-Time Data Monitoring:** Connect to an OpenNetics device and view live sensor data. The
  application plots the data on a graph, while showing the raw readings beside it. Click a line's
  legend square to hide or show it.
- **Data Exporting:** Save read data to a `.txt` file for future analysis or backup.
- **Gesture Recording:** Record a gesture several times over, discarding or restarting any run, for a
  consistent set of samples to build models from.
- **Machine Learning Integration:** Train the recorded runs into Gaussian mixture models, one set per
  sensor, saved as a `.ges` file through the `opennetics` library. Saving over an existing file
  asks first. Updating an existing gesture file is not supported yet.

### Download

Each release on GitHub carries standalone binaries that run without Python installed:
`capture-srm-linux-x64` for Linux and `capture-srm-macos-arm64` for macOS on Apple silicon.



[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border-orange.json)](https://github.com/karshosphere/template-python)

## Setup

### Requirements

* [uv](https://docs.astral.sh/uv/), which fetches Python 3.13 and the dependencies
* make
* On Linux, the libraries Qt needs to draw a window; the dev container's `Dockerfile` lists them

### Build

```bash
$ make build
```

### Run

```bash
$ uv run main
$ uv run main --version
```

`--version` prints the package version, the same one `make release` puts on the wheel; see Release below.
`python -m capture_srm` starts the app too.



## Testing

### Run all tests

```bash
$ make test
```

### Formatting

```bash
$ make format           # format in place
$ make format-dry-run   # list files that need formatting
```



## Documentation

* [Project Structure](docs/project_structure.md): repository layout and module responsibilities

### Contributing

Contributions are welcome. Feel free to submit issues or pull requests to improve Gesture Tracker.




## Release

`make release` builds a wheel and an sdist into `dist/`. They install on any platform with Python 3.13.

It also builds a standalone binary with [Nuitka](https://nuitka.net), named for the platform and architecture it was built on, such as `capture-srm-linux-x64` or `capture-srm-macos-arm64`, which runs without Python installed. Nuitka builds only for the machine it runs on, so CI builds the Linux binary in the dev container and the macOS one on its macOS runner, which `make native-setup` prepares.

The package version comes from the release tags through setuptools-scm, so there is nothing to bump. In CI it is the version being released; locally it is worked out from `git describe`, which gives a development version such as `0.0.1.dev1+g1234abc` before the first tag, or `0.0.0` without git.



## Copier Update

The project uses [Copier](https://copier.readthedocs.io/en/stable/) to manage its template. When the template is updated, the project can be easily brought up to date by running the following command from the project root:

```bash
$ copier update --defaults --answers-file .copier-py-answers.yml
```
When the `--defaults` option is used, copier update skips all previously answered questions and prompts only for newly introduced ones.

