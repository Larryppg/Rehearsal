"""Local 16 kHz Sherpa-ONNX recognizer and packet timing."""
from array import array
from hashlib import file_digest
from importlib.util import find_spec
from pathlib import Path
import struct
from sys import byteorder
from uuid import uuid4

SAMPLE_RATE = 16000
PACKET_SAMPLES = 1600
MAX_SAMPLES = SAMPLE_RATE * 4 * 60 * 60
FILES = {
    "encoder-epoch-99-avg-1.int8.onnx": (
        181895032, "8fa764187a261844f859d7143ebaa563af5d10adfece4c18a8f414c88cba2a9b"),
    "decoder-epoch-99-avg-1.onnx": (
        13876452, "2e3b5ec371f8899ee6acd829fd753ba45772df57a91bdf37cde3136354e7db7d"),
    "joiner-epoch-99-avg-1.int8.onnx": (
        3228404, "1ed689c5ed19dbaa725d9d191bb4822b5f4855a39e1ffd28cbc1f340d25b2ee0"),
    "tokens.txt": (56317, "a8e0e4ec53810e433789b54a5c0134a7eaa2ffca595a6334d54c00da858841d3"),
}
REPOSITORY = "csukuangfj/sherpa-onnx-streaming-zipformer-bilingual-zh-en-2023-02-20"
REVISION = "98590b7ed6443e77b714204da2757d75e1a642f4"


def verified(path: Path, size: int, sha: str) -> bool:
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest() == sha


def packet(raw: bytes) -> tuple[int, int, bytes]:
    if len(raw) < 10 or len(raw) > 8 + PACKET_SAMPLES * 2 or len(raw) % 2:
        raise ValueError("Invalid PCM packet length")
    seq, offset = struct.unpack_from("<II", raw)
    samples = (len(raw) - 8) // 2
    if offset != seq * PACKET_SAMPLES or offset + samples > MAX_SAMPLES:
        raise ValueError("Invalid PCM sample offset")
    return seq, offset, raw[8:]


class SpeechActivity:
    def __init__(self):
        self.active_samples = 0
        self.high = 0
        self.low = 0
        self.in_speech = False
        self.pending = []

    def feed(self, values: list[float]) -> None:
        self.pending.extend(values)
        for index in range(0, len(self.pending) - 319, 320):
            frame = self.pending[index:index + 320]
            loud = sum(sample * sample for sample in frame) >= 320 * (.01 ** 2)
            if loud:
                self.high += 1
                self.low = 0
                if self.in_speech:
                    self.active_samples += 320
                elif self.high >= 3:
                    self.active_samples += 3 * 320
                    self.in_speech = True
            else:
                self.high = 0
                self.low += 1
                if self.low >= 10:
                    self.in_speech = False
        self.pending = self.pending[len(self.pending) // 320 * 320:]


def detect_language(text: str) -> str:
    zh = any("\u3400" <= char <= "\u9fff" for char in text)
    en = any(char.isascii() and char.isalpha() for char in text)
    return "mixed" if zh and en else "zh" if zh else "en" if en else "unknown"


class SherpaSpeech:
    def __init__(self, directory: Path, threads: int, session_offset: int):
        import sherpa_onnx

        for name, (size, sha) in FILES.items():
            if not verified(directory / name, size, sha):
                raise ValueError("Model files failed integrity verification")
        encoder, decoder, joiner, tokens = (str(directory / name) for name in FILES)
        self.recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=tokens, encoder=encoder, decoder=decoder, joiner=joiner, num_threads=threads,
            sample_rate=SAMPLE_RATE, feature_dim=80, provider="cpu", enable_endpoint_detection=True,
            rule1_min_trailing_silence=2.4, rule2_min_trailing_silence=0.8,
            rule3_min_utterance_length=20.0, decoding_method="greedy_search",
        )
        self.origin = session_offset
        self.end = 0

    def start(self, source_id: str, epoch: int) -> None:
        self.source = source_id
        self.epoch = epoch
        self.reset(0)

    def reset(self, offset: int) -> None:
        self.stream = self.recognizer.create_stream()
        self.start_sample = self.end = offset
        self.chunk_id = uuid4().hex
        self.activity = SpeechActivity()
        self.last_preview_at = offset
        self.preview = ""

    def _decode(self) -> str:
        while self.recognizer.is_ready(self.stream):
            self.recognizer.decode_stream(self.stream)
        return self.recognizer.get_result(self.stream).strip()

    def _chunk(self, text: str, kind: str) -> dict:
        start = self.origin + self.start_sample // 16
        end = self.origin + self.end // 16
        return {"chunk_id": self.chunk_id, "source_id": self.source, "epoch": self.epoch,
                "start_ms": start, "end_ms": end, "text": text[:16000],
                "language": detect_language(text), "kind": kind, "confidence": None,
                "active_speech_ms": min(end - start, self.activity.active_samples // 16)}

    def accept(self, pcm: bytes, sample_index: int) -> list[dict]:
        values = array("h")
        values.frombytes(pcm)
        if byteorder != "little":
            values.byteswap()
        waveform = [value / 32768.0 for value in values]
        if sample_index != self.end:
            self.reset(sample_index)
        self.end = sample_index + len(waveform)
        self.stream.accept_waveform(SAMPLE_RATE, waveform)
        self.activity.feed(waveform)
        text = self._decode()
        if self.recognizer.is_endpoint(self.stream) or self.end - self.start_sample >= 20 * SAMPLE_RATE:
            output = self.flush()
            self.reset(self.end)
            return output
        if text and text != self.preview and self.end - self.last_preview_at >= SAMPLE_RATE // 5:
            self.preview = text
            self.last_preview_at = self.end
            return [self._chunk(text, "partial")]
        return []

    def flush(self) -> list[dict]:
        if self.end <= self.start_sample:
            return []
        self.stream.accept_waveform(SAMPLE_RATE, [0.0] * int(SAMPLE_RATE * .66))
        self.stream.input_finished()
        text = self._decode()
        return [self._chunk(text, "final")] if text else []

    def close(self) -> None:
        self.stream = None


def available(directory: Path) -> bool:
    try:
        return find_spec("sherpa_onnx") is not None and all(
            (directory / name).stat().st_size == size for name, (size, _) in FILES.items()
        )
    except OSError:
        return False
