"""Shutdown with a simulated PCM. No device is opened."""
from unittest.mock import Mock, patch

import alsaaudio

from ovos_microphone_plugin_alsa import AlsaMicrophone


def test_stop_does_not_wait_for_a_concurrent_reader():
    mic = AlsaMicrophone()
    mic._queue.put_nowait(b"old")
    with patch.object(mic._queue, "empty", side_effect=AssertionError("racy check")):
        mic.stop()
    assert mic._queue.get_nowait() is None
    assert mic._queue.empty()


def test_stop_bounds_join_and_keeps_track_of_a_stalled_worker():
    worker = Mock()
    worker.is_alive.return_value = True
    mic = AlsaMicrophone(_thread=worker)
    mic.stop()
    worker.join.assert_called_once_with(timeout=1.0)
    assert mic._thread is worker
    worker.is_alive.return_value = False
    mic.stop()
    assert mic._thread is None


@patch("ovos_microphone_plugin_alsa.LOG")
@patch("ovos_microphone_plugin_alsa.alsaaudio.PCM")
def test_stop_cancels_remaining_attempts(pcm, log):
    mic = AlsaMicrophone(audio_retries=3)
    mic._is_running = True

    def fail(**kwargs):
        mic.stop()
        raise OSError("device unavailable")

    pcm.side_effect = fail
    mic._run()
    pcm.assert_called_once()
    log.exception.assert_called_once()


@patch("ovos_microphone_plugin_alsa.LOG")
@patch("ovos_microphone_plugin_alsa.alsaaudio.PCM")
def test_idle_period_and_stop_during_read(pcm, log):
    mic = AlsaMicrophone(chunk_size=4, timeout=0, audio_retries=2)
    mic._is_running = True
    reads = iter([(0, b""), (1, b"ab"), (1, b"cd")])
    received = []

    def read():
        try:
            return next(reads)
        except StopIteration:
            received.append(mic.read_chunk())
            mic.stop()
            return 2, b"late"

    pcm.return_value.read.side_effect = read
    mic._run()
    pcm.assert_called_once()
    assert pcm.call_args.kwargs["mode"] == alsaaudio.PCM_NONBLOCK
    pcm.return_value.close.assert_called_once()
    log.warning.assert_not_called()
    assert received == [b"abcd"]
    assert mic._queue.get_nowait() is None
    assert mic._queue.empty()
