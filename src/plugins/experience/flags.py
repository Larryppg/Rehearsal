"""C13 enhancement flags. The baseline is always available."""
from dataclasses import dataclass, field

DEFAULT_FLAGS = {
    "ENABLE_C_ENHANCED_CONSOLE": False,
    "ENABLE_C_REPLAY_STUDIO": False,
    "ENABLE_C_COMPARISON": False,
}


@dataclass
class EnhancementRegistry:
    flags: dict[str, bool] = field(default_factory=dict)
    failures: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.flags = {name: self.flags.get(name) is True for name in DEFAULT_FLAGS}
        self.failures = {name: "unavailable" for name in DEFAULT_FLAGS if name in self.failures}

    def enabled(self, flag: str) -> bool:
        return flag in DEFAULT_FLAGS and self.flags.get(flag) is True and flag not in self.failures

    def state(self, flag: str) -> str:
        if flag in DEFAULT_FLAGS and flag in self.failures:
            return "FALLBACK"
        return "ENHANCED" if self.enabled(flag) else "BASELINE"

    def record_failure(self, flag: str, error: str) -> None:
        # Error messages may contain transcripts, local paths or credentials.
        if flag in DEFAULT_FLAGS:
            self.failures[flag] = "unavailable"

    def view_model(self) -> dict[str, object]:
        return {
            "flags": {name: self.flags.get(name) is True for name in DEFAULT_FLAGS},
            "states": {name: self.state(name) for name in DEFAULT_FLAGS},
            "failures": {name: "unavailable" for name in DEFAULT_FLAGS if name in self.failures},
            "baseline_available": True,
        }
