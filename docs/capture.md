# Capture
<!-- agent-hint
covers: the capture thread, chunks, device errors, retries, stop and log messages
source: ovos_microphone_plugin_alsa/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: python.md
-->

This page tells you how audio goes from the device to the listener. Use it when the listener gets no audio or does not stop.

```mermaid
flowchart LR
    device[ALSA device] -->|read| thread[capture thread, applies multiplier]
    thread --> buffer[buffer]
    buffer -->|chunk_size bytes| queue[queue]
    queue -->|read_chunk| listener[listener]
```

## Chunks

`start()` starts a capture thread and returns. The thread opens the device in signed little-endian format, 16-bit or 32-bit.

The thread adds the data of each read to a buffer. When the buffer holds `chunk_size` bytes, the thread puts one chunk in a queue. `period_size` and `chunk_size` are separate values.

With the default values, a chunk holds 2048 frames. That is 0.128 seconds of audio.

`read_chunk()` takes the next chunk from the queue. When no chunk arrives within `timeout` seconds, it returns `None`. The queue has no size limit, so read the chunks continuously.

When `multiplier` is not `1.0`, the thread multiplies each sample by it before the data goes into the buffer.

## Device errors and retries

A device error stays in the capture thread. `start()` raises no error for it.

The thread makes `audio_retries` + 1 attempts:

1. The attempt opens the device and reads from it.
2. An error at the open or at a read ends the attempt.
3. The plugin logs the error and waits `audio_retry_delay` seconds.
4. The next attempt starts.

A successful read does not reset the count of attempts. After the last attempt, the thread ends. `read_chunk()` gives the chunks that remain in the queue. Then each call returns `None` after `timeout` seconds.

The OpenVoiceOS listener ignores a `None` chunk and reads again. Thus the listener continues to run, but it gets no audio. Correct the cause, then restart the listener.

A read that gives a length of zero or less is not an error of an attempt. The plugin logs a warning and reads again.

## Stop

`stop()` empties the queue and puts `None` in it, so that a `read_chunk()` call that waits can return. Then it waits for the capture thread to end.

The wait has no time limit. A device that does not answer can hold `stop()`. See [issue #4](https://github.com/OpenVoiceOS/ovos-microphone-plugin-alsa/issues/4).

The attempt loop does not check for `stop()`. The thread runs each attempt that remains before it ends. When `audio_retries` is more than `0`:

- A device that works opens and closes one time for each attempt that remains.
- A device that fails also adds `audio_retry_delay` seconds for each attempt that remains.

## Log messages

| Message starts with | Level | Meaning |
| :--- | :--- | :--- |
| `Opening microphone` | debug | An attempt starts. The message gives the device, rate, width and channels. |
| `Bad chunk length` | warning | A read gave no data. |
| `Failed to open microphone` | error | The open or a read raised an error. The log holds the traceback. |
| `Unexpected error in ALSA microphone thread` | error | The thread ended. A `sample_width` other than `2` or `4` gives this message. |

---
[Home](index.md) · [Next →](python.md)
