# Capture Srm

Desktop app that reads an OpenNetics sensor board over serial, plots it live and trains gesture models into .ges files.



[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border-orange.json)](https://github.com/karshosphere/template-python)

## Setup

### Requirements

* Add system requirements here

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




## Release

`make release` builds a wheel and an sdist into `dist/`. They install on any platform with Python 3.13.

It also builds a standalone binary with [Nuitka](https://nuitka.net), named `capture-srm-linux-x64` or `capture-srm-linux-arm64`, which runs without Python installed. Nuitka builds only for the machine it runs on, so the binary is for Linux on the dev container's architecture; CI builds the x64 one.

The package version comes from the release tags through setuptools-scm, so there is nothing to bump. In CI it is the version being released; locally it is worked out from `git describe`, which gives a development version such as `0.0.1.dev1+g1234abc` before the first tag, or `0.0.0` without git.



## Copier Update

The project uses [Copier](https://copier.readthedocs.io/en/stable/) to manage its template. When the template is updated, the project can be easily brought up to date by running the following command from the project root:

```bash
$ copier update --defaults --answers-file .copier-py-answers.yml
```
When the `--defaults` option is used, copier update skips all previously answered questions and prompts only for newly introduced ones.

