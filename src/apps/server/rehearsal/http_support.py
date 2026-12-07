import json

from fastapi import Request
from starlette.exceptions import HTTPException

from rehearsal_core import require
from src.packages.contracts import ContractError, DOC, validate


async def body(request: Request, schema: str | None = None) -> DOC:
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        require(len(data) <= 1024 * 1024, "PAYLOAD_TOO_LARGE", "请求超出大小限制")
    try:
        value = json.loads(data, parse_constant=reject_constant)
    except (ValueError, RecursionError) as exc:
        raise ContractError("BAD_SCHEMA", "请求需要有效的 JSON") from exc
    require(isinstance(value, dict), "BAD_SCHEMA", "请求必须是 JSON 对象")
    return validate(schema, value) if schema else value


def reject_constant(value: str):
    raise ValueError("Non-finite numbers are not valid JSON")


def fields(data: DOC, **expected: type) -> DOC:
    require(set(data) == set(expected)
            and all(type(data[key]) is kind for key, kind in expected.items()),
            "BAD_SCHEMA", "请求字段不符合接口约定")
    return data


def bearer(request: Request) -> str | None:
    value = request.headers.get("authorization", "")
    parts = value.split()
    return parts[1] if len(parts) == 2 and parts[0].lower() == "bearer" else None


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
