# Project tasks. CI runs format-dry-run, build, test and release.

PACKAGE := capture_srm

# CI passes the version it releases; without it, setuptools-scm reads the tags
ifdef VERSION
export SETUPTOOLS_SCM_PRETEND_VERSION := $(VERSION)
endif

# Nuitka builds only for the machine it runs on, so CI makes one binary per runner: Linux and macOS
OS := $(patsubst Darwin,macos,$(patsubst Linux,linux,$(shell uname -s)))
ARCH := $(patsubst x86_64,x64,$(patsubst aarch64,arm64,$(shell uname -m)))
BINARY := capture-srm-$(OS)-$(ARCH)

.PHONY: native-setup build format format-dry-run test release

# the macOS runner has Homebrew and Xcode's clang; uv fetches Python itself
native-setup:
	command -v uv > /dev/null || brew install uv

build:
	uv sync --locked
	uv run --locked python -m compileall -q $(PACKAGE)

format:
	uv run --locked ruff format .

format-dry-run:
	uv run --locked ruff format --check .

test:
	uv run --locked pytest

release:
	rm -rf dist
	uv build --no-create-gitignore --out-dir dist
	uv run --locked python -m nuitka --mode=onefile --python-flag=-m \
		--enable-plugin=pyside6 --assume-yes-for-downloads \
		--output-dir=build/nuitka --output-filename=$(BINARY) $(PACKAGE)
	cp build/nuitka/$(BINARY) dist/
