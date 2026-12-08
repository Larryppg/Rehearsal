from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest

from src.plugins.perception import LocalVoice, VoiceStore
from src.plugins.perception.voice import BYTES_PER_SECOND


def sample_pcm(marker, seconds):
    return bytes((marker, 0)) * (seconds * BYTES_PER_SECOND // 2)


def synthetic_encoder(pcm):
    return {1: (1, 0, 0), 2: (0, 1, 0), 3: (0, 0, 1), 4: (1, 1, 0)}[pcm[0]]


def match(service, marker):
    return service.match(sample_pcm(marker, 2), {"a", "b"}, threshold=.65, min_margin=.15, timeout_seconds=.5)


def test_opt_in_registration_reject_unknown_ambiguous_and_delete(tmp_path):
    store = VoiceStore(tmp_path, "plan-b", "a" * 64)
    service = LocalVoice(store, synthetic_encoder)
    with pytest.raises(PermissionError):
        service.enroll("a", sample_pcm(1, 20))
    with pytest.raises(ValueError):
        service.enroll("a", sample_pcm(1, 19), consented=True)
    assert not list(tmp_path.rglob("*.json"))
    assert service.enroll("a", sample_pcm(1, 20), consented=True)
    assert service.enroll("b", sample_pcm(2, 40), consented=True)
    assert match(service, 1)[1].candidate_id == "a"
    assert match(service, 3)[1].candidate_id is None
    assert match(service, 4)[1].candidate_id is None
    service.withdraw("a")
    assert match(service, 1)[1].candidate_id is None
    service.delete("b")
    service.delete("b")
    assert match(service, 2) == ("READY", None)
    assert not list(tmp_path.rglob("*.*"))


def test_withdraw_during_enrollment_cannot_restore_reference(tmp_path):
    started, finish = Event(), Event()

    def delayed(pcm):
        started.set()
        assert finish.wait(2)
        return synthetic_encoder(pcm)

    service = LocalVoice(VoiceStore(tmp_path, "plan-b", "a" * 64), delayed)
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(service.enroll, "a", sample_pcm(1, 20), consented=True)
        try:
            assert started.wait(1)
            service.withdraw("a")
        finally:
            finish.set()
        assert result.result(timeout=2) is False
    assert not list(tmp_path.rglob("*.json"))


def test_store_disallows_repository_and_different_model_profiles(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    with pytest.raises(ValueError, match="outside repositories"):
        VoiceStore(repo, "scope", "a" * 64)
    first = LocalVoice(VoiceStore(tmp_path, "scope", "a" * 64), synthetic_encoder)
    assert first.enroll("a", sample_pcm(1, 20), consented=True)
    second = LocalVoice(VoiceStore(tmp_path, "scope", "b" * 64), synthetic_encoder)
    assert match(second, 1) == ("READY", None)


def test_slow_voice_worker_times_out_and_discards_its_pending_result(tmp_path):
    finish = Event()

    def slow(pcm):
        finish.wait(2)
        return synthetic_encoder(pcm)

    service = LocalVoice(VoiceStore(tmp_path, "scope", "a" * 64), slow)
    try:
        args = {"threshold": .65, "min_margin": .15, "timeout_seconds": .02}
        assert service.match(sample_pcm(1, 2), {"a"}, **args) == ("TIMEOUT", None)
        assert service.match(sample_pcm(1, 2), {"a"}, **args) == ("BUSY", None)
    finally:
        finish.set()
