# Use from Python
<!-- agent-hint
covers: the AlsaMicrophone class, its methods and loading through the factory
source: ovos_microphone_plugin_alsa/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: capture.md
-->

This page is for a program that reads the microphone without the OpenVoiceOS listener. The [README](../README.md#example) has a script that records a WAV file.

## The class

`ovos_microphone_plugin_alsa.AlsaMicrophone` is a dataclass. It is a subclass of the `Microphone` template of ovos-plugin-manager. Its constructor takes each plugin key and audio format key of the [README](../README.md#configuration) as a keyword argument.

| Method | Returns | Effect |
| :--- | :--- | :--- |
| `start()` | `None` | Starts the capture thread. |
| `read_chunk()` | `bytes` or `None` | Gives the next chunk. `None` means that no chunk arrived within `timeout` seconds, or that `stop()` ended the wait. |
| `stop()` | `None` | Ends the capture thread and waits for it. |

`read_chunk()` lets `KeyboardInterrupt` and other unexpected exceptions reach the caller.

`read_chunk()` raises `AssertionError` with the text `Not running` before `start()` and after `stop()`.

`start()` raises `AssertionError` with the text `Already started` when you call it two times without `stop()`. This also applies when the thread ended because of an error.

`stop()` leaves a `None` in the queue when no `read_chunk()` call waits. After you start the same object again, the first `read_chunk()` call can return that `None` immediately. Make a new `AlsaMicrophone` object for each recording.

The template adds two read-only properties: `frames_per_chunk` and `seconds_per_chunk`.

## Load the plugin from a configuration

The entry point name of the plugin is `ovos-microphone-plugin-alsa`. The factory of ovos-plugin-manager loads it by that name, with the same block as `listener.microphone` in `mycroft.conf`.

```python
from ovos_plugin_manager.microphone import OVOSMicrophoneFactory

mic = OVOSMicrophoneFactory.create({
    "module": "ovos-microphone-plugin-alsa",
    "ovos-microphone-plugin-alsa": {"device": "default"},
})
mic.start()
chunk = mic.read_chunk()
mic.stop()
```

When you give no argument, `create()` reads `listener.microphone` from the OpenVoiceOS configuration. When the plugin does not load and no fallback is left, `create()` raises the error.

---
[← Prev](capture.md) · [Home](index.md)
