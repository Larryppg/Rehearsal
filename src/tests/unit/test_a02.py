import json
from pathlib import Path
import subprocess

import pytest
from pydantic import ValidationError

from src.packages.contracts import ContractError, ERROR_HTTP, SCHEMA, object_adapter, validate
from src.packages.contracts.generate_types import render

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "src/tests/fixtures"
CONTRACTS = ROOT / "src/packages/contracts"


@pytest.mark.parametrize(("filename", "name"), [
    ("session_simulation.json", "FixtureBundle"), ("observation.json", "Observation"),
    ("proposal.json", "Proposal"), ("public_view.json", "PublicView"),
])
def test_contract_roundtrip(filename, name, tmp_path):
    source = (FIXTURES / filename).read_text(encoding="utf-8")
    model = object_adapter(name)
    value = model.validate_json(source)
    script = "process.stdout.write(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8'))))"
    result = subprocess.run(["node", "-e", script], input=model.dump_json(value),
                            capture_output=True, check=True)
    assert model.validate_json(result.stdout) == json.loads(source)


def test_negative_contracts():
    examples = json.loads((FIXTURES / "invalid_contracts.json").read_text(encoding="utf-8"))
    for entry in examples["cases"]:
        with pytest.raises(ContractError, match=f"Invalid {entry['type']}"):
            validate(entry["type"], entry["value"])
        with pytest.raises(ValidationError):
            object_adapter(entry["type"]).validate_python(entry["value"])


def test_types_and_errors_are_in_sync():
    assert (CONTRACTS / "types.ts").read_text(encoding="utf-8") == render()
    assert set(ERROR_HTTP) == set(SCHEMA["$defs"]["CommandResult"]["properties"]["code"]["enum"])
    assert ERROR_HTTP["PROPOSAL_EXPIRED"] == 409
    assert ERROR_HTTP["FORBIDDEN"] == 403
