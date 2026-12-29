# ovos-microphone-plugin-alsa
<!-- agent-hint
covers: what the plugin does, install, mycroft.conf keys and one Python example
source: ovos_microphone_plugin_alsa/__init__.py, pyproject.toml, test/test_microphone.py
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

This [OpenVoiceOS](https://github.com/OpenVoiceOS) microphone plugin captures audio for the listener from an ALSA device. ALSA is the sound system of the Linux kernel.

The default configuration of [ovos-config](https://github.com/OpenVoiceOS/ovos-config) selects this plugin. It names [ovos-microphone-plugin-sounddevice](https://github.com/OpenVoiceOS/ovos-microphone-plugin-sounddevice) as the fallback.

## Install

```bash
uv pip install ovos-microphone-plugin-alsa
```

Run the command in the environment that runs the listener. Then restart the listener. The `linux` extra of [ovos-dinkum-listener](https://github.com/OpenVoiceOS/ovos-dinkum-listener) also installs the plugin.

The install builds [pyalsaaudio](https://pypi.org/project/pyalsaaudio/) from source. The system needs a C compiler and the ALSA development headers. On Debian and Ubuntu, the headers are in `libasound2-dev`.

## Configuration

Set the module name in `mycroft.conf`. Put the plugin settings in a block under `listener.microphone`, and give the block the module name. The plugin does not read a setting that is directly in `listener.microphone`.

```json
{
  "listener": {
    "microphone": {
      "module": "ovos-microphone-plugin-alsa",
      "ovos-microphone-plugin-alsa": {
        "device": "default",
        "period_size": 1024,
        "multiplier": 1.0
      }
    }
  }
}
```

Restart the listener after you change a value.

| Plugin key | Default | Effect |
| :--- | :--- | :--- |
| `device` | `"default"` | ALSA PCM name of the capture device. |
| `period_size` | `1024` | Frames in one ALSA period. |
| `timeout` | `5.0` | Seconds that `read_chunk()` waits for a chunk before it returns `None`. |
| `multiplier` | `1.0` | Factor for each sample. A value above 1 makes the audio louder. A value below 1 makes it quieter. |
| `audio_retries` | `0` | Number of extra attempts after a device error. |
| `audio_retry_delay` | `0.0` | Seconds to wait between a failed attempt and its retry. A stop ends the wait. |

The command `arecord -L`, from `alsa-utils`, lists the ALSA PCM names of your machine.

The audio format keys come from the [`Microphone` template](https://github.com/OpenVoiceOS/ovos-plugin-manager/blob/dev/ovos_plugin_manager/templates/microphone.py) of ovos-plugin-manager. Keep the defaults, unless the program that reads the audio expects a different format.

| Audio format key | Default | Effect |
| :--- | :--- | :--- |
| `sample_rate` | `16000` | Samples per second. |
| `sample_width` | `2` | Bytes per sample: `2` for 16-bit or `4` for 32-bit. With a different value, the plugin captures no audio. |
| `sample_channels` | `1` | Number of channels. |
| `chunk_size` | `4096` | Bytes in each chunk that `read_chunk()` returns. |

A key that the plugin does not have stops the load of the plugin.

The `fallback_module` key, in the same block, names the plugin to load when this plugin does not load. Give the fallback plugin a block of its own under `listener.microphone`. The block can be empty.

A device that does not open is not a load failure. It does not start the fallback. [Capture](docs/capture.md) tells you what occurs then.

## Example

This script records approximately 5 seconds from the default device into `capture.wav`.

```python
import wave

from ovos_microphone_plugin_alsa import AlsaMicrophone

mic = AlsaMicrophone(device="default")
mic.start()
with wave.open("capture.wav", "wb") as wav:
    wav.setnchannels(mic.sample_channels)
    wav.setsampwidth(mic.sample_width)
    wav.setframerate(mic.sample_rate)
    for _ in range(40):
        chunk = mic.read_chunk()
        if chunk is None:  # no audio within the timeout
            break
        wav.writeframes(chunk)
mic.stop()
```

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Capture](docs/capture.md) | Chunks, device errors, retries, stop and log messages |
| [Use from Python](docs/python.md) | The class, its methods and the plugin factory |
| [Microphone plugins, OpenVoiceOS technical manual](https://openvoiceos.github.io/beta-technical-manual/mic-plugins/) | The microphone plugins of OpenVoiceOS and how to select one |

## Credits

The source file holds a copyright notice of Mycroft AI Inc. `pyproject.toml` names JarbasAi as the author.

## License

Apache License 2.0. See [LICENSE](LICENSE).
