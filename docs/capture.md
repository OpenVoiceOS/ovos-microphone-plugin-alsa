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

`start()` starts a capture thread and returns. The thread opens the device in non-blocking mode with signed little-endian samples, 16-bit or 32-bit.

The thread adds the data of each read to a buffer. When the buffer holds `chunk_size` bytes, the thread puts one chunk in a queue. `period_size` and `chunk_size` are separate values.

With the default values, a chunk holds 2048 frames. That is 0.128 seconds of audio.

`read_chunk()` takes the next chunk from the queue. When no chunk arrives within `timeout` seconds, it returns `None`. The queue has no size limit, so read the chunks continuously.

When `multiplier` is not `1.0`, the thread multiplies each sample by it before the data goes into the buffer.

## Device errors and retries

A device error stays in the capture thread. `start()` raises no error for it.

The thread makes `audio_retries` + 1 attempts:

1. The attempt opens the device and reads from it.
2. An error at the open or at a read ends the attempt.
3. The plugin logs the error. If another attempt remains, it waits `audio_retry_delay` seconds.
4. The next attempt starts.

A successful read does not reset the count of attempts. After the last attempt, the thread ends. `read_chunk()` gives the chunks that remain in the queue. Then each call returns `None` after `timeout` seconds.

The OpenVoiceOS listener ignores a `None` chunk and reads again. Thus the listener continues to run, but it gets no audio. Correct the cause, then restart the listener.

In non-blocking mode, a read with length zero means that no new period is ready. A negative length gives a warning. In both cases the thread waits briefly before reading again. Neither counts as a failed attempt.

## Stop

`stop()` signals the thread, discards queued chunks and puts `None` in the queue to wake a waiting reader. It interrupts the wait between retries and the short wait for data. The thread closes its own device and skips the remaining attempts.

`stop()` waits up to one second for the capture thread. If a device call still holds the thread, the plugin logs a warning and returns. It keeps track of the thread so the same microphone cannot start another recording until the old thread exits.

## Log messages

| Message starts with | Level | Meaning |
| :--- | :--- | :--- |
| `Opening microphone` | debug | An attempt starts. The message gives the device, rate, width and channels. |
| `Bad chunk length` | warning | A read gave a negative length. |
| `Microphone thread is still stopping` | warning | The capture thread did not exit within one second. |
| `Failed to open microphone` | error | The open or a read raised an error. The log holds the traceback. |
| `Unexpected error in ALSA microphone thread` | error | The thread ended. A `sample_width` other than `2` or `4` gives this message. |

---
[Home](index.md) · [Next →](python.md)
