# ovos-microphone-plugin-alsa

An OpenVoiceOS microphone plugin that captures audio from an ALSA device with `pyalsaaudio`.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_microphone_plugin_alsa/__init__.py` | `AlsaMicrophone`, the whole plugin |
| `ovos_microphone_plugin_alsa/version.py` | Version block that the release workflows write |
| `pyproject.toml` | Metadata, dependencies and the `opm.microphone` entry point |
| `test/test_microphone.py` | Tests of the interface and the defaults. They open no device. |
| `README.md`, `docs/` | User documentation |
| `docs/check_examples.py` | Compares the documentation with the source |

## Setup and tests

The build of `pyalsaaudio` needs the ALSA development headers (`libasound2-dev`).

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e '.[test]' ruff
.venv/bin/pytest test                        # build-tests.yml
.venv/bin/ruff check .                       # lint.yml
python3 docs/check_examples.py               # documentation
```

## Rules

- `test/test_microphone.py` fixes the defaults `device`, `period_size`, `multiplier`, `sample_rate`, `sample_width` and `sample_channels`.
- The tests expect `read_chunk()` to raise `AssertionError` with `Not running` before `start()`.
- The tests open no capture device. Do not call `start()` in a test.
- `opm-check.yml` fails when the package does not build or install. It also reports if ovos-plugin-manager finds the entry point, imports the class and accepts its interface. Read the report: an error in it does not fail the job.
- `license_check.yml` and `pip_audit.yml` check the dependencies of each pull request to `dev`. `license_check.yml` fails on a dependency licence that it does not accept.
- A known vulnerability does not fail `pip_audit.yml`, and a ruff finding does not fail `lint.yml`. Read the two reports. An actionlint finding in a workflow file fails `lint.yml`.
- `release_workflow.yml` writes `version.py` and `CHANGELOG.md` after a merge to `dev` that changes more than documentation pages. Do not edit them by hand.
- A change of a plugin key, a default or a log message needs the same change in `README.md` or `docs/`.
- `docs/check_examples.py` compares the plugin keys and their defaults, the defaults that the tests assert, and the start and level of each log message.
