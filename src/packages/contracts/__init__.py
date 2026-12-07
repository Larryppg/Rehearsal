"""Authoritative v1 JSON Schema validation and provider contracts."""
from functools import lru_cache
import json
from pathlib import Path
from typing import Annotated, Any, Protocol

from jsonschema import Draft202012Validator, FormatChecker
from pydantic import BeforeValidator, TypeAdapter

VERSION = "1.0.0"
SCHEMA = json.loads(Path(__file__).with_name("schema.json").read_text(encoding="utf-8"))
DOC = dict[str, Any]
ERROR_HTTP = {
    "OK": 200, "BAD_SCHEMA": 400, "UNAUTHENTICATED": 401, "FORBIDDEN": 403,
    "NOT_FOUND": 404, "REV_CONFLICT": 409, "DUPLICATE_CONFLICT": 409,
    "PROPOSAL_EXPIRED": 409, "INVALID_STATE": 409, "CONSTRAINT_VIOLATION": 422,
    "PAYLOAD_TOO_LARGE": 413, "RATE_LIMIT": 429, "PROVIDER_UNAVAILABLE": 503,
    "INTERNAL": 500,
}


class ContractError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@lru_cache
def validator(name: str):
    SCHEMA["$defs"][name]
    return Draft202012Validator(
        {**SCHEMA, "$ref": f"#/$defs/{name}"}, format_checker=FormatChecker(),
    )


def validate(name: str, value: Any) -> Any:
    error = next(validator(name).iter_errors(value), None)
    if error is not None:
        raise ContractError("BAD_SCHEMA", f"Invalid {name}")
    return value


@lru_cache
def object_adapter(name: str) -> TypeAdapter[DOC]:
    def check(value):
        return validate(name, value)

    return TypeAdapter(Annotated[DOC, BeforeValidator(check)])


class SpeechProvider(Protocol):
    def start(self, source_id: str, epoch: int) -> None: ...
    def accept(self, pcm: bytes, sample_index: int) -> list[DOC]: ...
    def flush(self) -> list[DOC]: ...
    def close(self) -> None: ...


class ObservationProvider(Protocol):
    def observe(self, chunk: DOC, ctx: DOC) -> list[DOC]: ...


class SchedulePolicy(Protocol):
    def propose(self, snapshot: DOC, plan: DOC, estimates: list[DOC]) -> DOC: ...


class SlideProvider(Protocol):
    def current(self) -> str | None: ...


class CueSink(Protocol):
    def deliver(self, cue: DOC) -> None: ...


class MediaStore(Protocol):
    def get_index(self, session_id: str) -> list[DOC]: ...
