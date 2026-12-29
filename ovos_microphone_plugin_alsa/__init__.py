# Copyright 2022 Mycroft AI Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
import audioop
import time
from dataclasses import dataclass, field
from queue import Empty, Queue
from threading import Event, Thread
from typing import Optional

import alsaaudio
from ovos_plugin_manager.templates.microphone import Microphone
from ovos_utils.log import LOG


@dataclass
class AlsaMicrophone(Microphone):
    device: str = "default"
    period_size: int = 1024
    timeout: float = 5.0
    multiplier: float = 1.0
    audio_retries: int = 0
    audio_retry_delay: float = 0.0
    _thread: Optional[Thread] = None
    _queue: "Queue[Optional[bytes]]" = field(default_factory=Queue)
    _is_running: bool = False
    _stop_event: Event = field(default_factory=Event, init=False, repr=False, compare=False)

    def start(self):
        if self._thread is not None and (self._is_running or self._thread.is_alive()):
            raise AssertionError("Already started")
        if self._stop_event.is_set():
            # Leave the previous stop marker for readers of the old queue.
            self._queue = Queue()
            self._stop_event.clear()
        self._is_running = True
        self._thread = Thread(target=self._run, daemon=True)
        self._thread.start()

    def read_chunk(self) -> Optional[bytes]:
        queue = self._queue
        assert self._is_running, "Not running"
        try:
            return queue.get(timeout=self.timeout)
        except Empty:
            return None

    def stop(self):
        self._is_running = False
        self._stop_event.set()
        while True:
            try:
                self._queue.get_nowait()
            except Empty:
                break
        self._queue.put_nowait(None)
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            if self._thread.is_alive():
                LOG.warning("Microphone thread is still stopping")
            else:
                self._thread = None

    def _run(self):
        try:
            assert self.sample_width in {
                2,
                4,
            }, "Only 16-bit and 32-bit sample widths are supported"

            for attempt in range(self.audio_retries + 1):
                if self._stop_event.is_set():
                    return
                try:
                    LOG.debug(
                        "Opening microphone (device=%s, rate=%s, width=%s, channels=%s)",
                        self.device,
                        self.sample_rate,
                        self.sample_width,
                        self.sample_channels,
                    )

                    mic = alsaaudio.PCM(
                        type=alsaaudio.PCM_CAPTURE,
                        mode=alsaaudio.PCM_NONBLOCK,
                        rate=self.sample_rate,
                        channels=self.sample_channels,
                        format=alsaaudio.PCM_FORMAT_S32_LE
                        if self.sample_width == 4
                        else alsaaudio.PCM_FORMAT_S16_LE,
                        device=self.device,
                        periodsize=self.period_size,
                    )

                    try:
                        full_chunk = b""
                        idle_wait = max(0.001, min(0.01, self.period_size / self.sample_rate / 2))

                        while self._is_running:
                            mic_chunk_length, mic_chunk = mic.read()
                            if self._stop_event.is_set():
                                return
                            if mic_chunk_length <= 0:
                                # In non-blocking mode zero means no period is ready.
                                if mic_chunk_length < 0:
                                    LOG.warning("Bad chunk length: %s", mic_chunk_length)
                                self._stop_event.wait(idle_wait)
                                continue

                            # Increase loudness of audio
                            if self.multiplier != 1.0:
                                mic_chunk = audioop.mul(
                                    mic_chunk, self.sample_width, self.multiplier
                                )

                            full_chunk += mic_chunk
                            while self._is_running and len(full_chunk) >= self.chunk_size:
                                self._queue.put_nowait(full_chunk[: self.chunk_size])
                                full_chunk = full_chunk[self.chunk_size:]

                            time.sleep(0.0)
                    finally:
                        mic.close()
                    return
                except Exception:
                    LOG.exception("Failed to open microphone")
                    if attempt < self.audio_retries:
                        self._stop_event.wait(self.audio_retry_delay)
        except Exception:
            LOG.exception("Unexpected error in ALSA microphone thread")
