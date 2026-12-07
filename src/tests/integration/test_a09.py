import struct

import pytest

from rehearsal import main
from rehearsal_speech import SpeechActivity, packet


def test_pcm_timing_and_rms_activity():
    data = struct.pack("<II", 2, 3200) + bytes(3200)
    assert packet(data) == (2, 3200, bytes(3200))
    with pytest.raises(ValueError):
        packet(data[:-1])
    with pytest.raises(ValueError):
        packet(struct.pack("<II", 2, 1600) + bytes(3200))
    vad = SpeechActivity()
    vad.feed([.05] * 640)
    assert vad.active_samples == 0
    vad.feed([.05] * 320)
    assert vad.active_samples == 960
    vad.feed([0.0] * 3200)
    assert not vad.in_speech
    assert vad.active_samples == 960
