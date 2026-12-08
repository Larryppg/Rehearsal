"""Explicitly provisioned offline CPU models. Imports are optional and lazy."""

from hashlib import file_digest
import json
from pathlib import Path
import re


def _verified_file(path, sha256):
    path = Path(path)
    if not path.is_absolute() or str(path).startswith("\\\\") or not path.is_file():
        raise ValueError("provision an absolute local model path")
    if not re.fullmatch(r"[a-f0-9]{64}", sha256):
        raise ValueError("model SHA-256 required")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != sha256:
            raise ValueError("model SHA-256 mismatch")
    return path.resolve()


class LocalSemanticEncoder:
    def __init__(self, directory, sha256):
        path = Path(directory)
        _verified_file(path / "model.safetensors", sha256)
        modules = json.loads((path / "modules.json").read_text(encoding="utf-8"))
        allowed = [("sentence_transformers.models.Transformer", ""),
                   ("sentence_transformers.models.Pooling", "1_Pooling")]
        if [(module["type"], module["path"]) for module in modules] != allowed:
            raise ValueError("unsupported local semantic model layout")
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(str(path.resolve()), device="cpu", local_files_only=True,
                                          trust_remote_code=False, token=False,
                                          model_kwargs={"use_safetensors": True})
        self.sha256 = sha256

    def __call__(self, texts):
        return self._model.encode(list(texts), batch_size=16, show_progress_bar=False,
                                  normalize_embeddings=True, convert_to_numpy=True)


class LocalSpeakerEncoder:
    def __init__(self, model, sha256):
        path = _verified_file(model, sha256)
        import numpy as np
        import sherpa_onnx

        self._numpy = np
        config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(path), num_threads=1,
                                                            debug=False, provider="cpu")
        self._model = sherpa_onnx.SpeakerEmbeddingExtractor(config)
        self.sha256 = sha256

    def __call__(self, pcm):
        samples = self._numpy.frombuffer(pcm, dtype="<i2").astype("float32") / 32768
        if float(self._numpy.sqrt(self._numpy.mean(samples ** 2))) < .004:
            raise ValueError("insufficient voice signal")
        stream = self._model.create_stream()
        stream.accept_waveform(16000, samples)
        stream.input_finished()
        if not self._model.is_ready(stream):
            raise ValueError("insufficient audio for embedding")
        return self._model.compute(stream)
