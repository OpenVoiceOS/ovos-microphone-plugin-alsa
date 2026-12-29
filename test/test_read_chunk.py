"""Exercise the read queue without opening a capture device."""
from unittest.mock import patch

import pytest

from ovos_microphone_plugin_alsa import AlsaMicrophone


def test_read_chunk_returns_audio_or_none_on_timeout():
    mic = AlsaMicrophone(timeout=0)
    mic._is_running = True
    mic._queue.put_nowait(b"audio")
    assert mic.read_chunk() == b"audio"
    assert mic.read_chunk() is None


@pytest.mark.parametrize("error", [KeyboardInterrupt, SystemExit, ValueError])
def test_read_chunk_propagates_unexpected_exceptions(error):
    mic = AlsaMicrophone()
    mic._is_running = True
    with patch.object(mic._queue, "get", side_effect=error), pytest.raises(error):
        mic.read_chunk()
