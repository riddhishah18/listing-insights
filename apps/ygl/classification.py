from dataclasses import dataclass


SOURCE_PRIORITY = {
    "internal": 5,
    "data_entry_service": 4,
    "public_info": 3,
    "direct_posting": 2,
    "mls": 1,
    "unknown": 0,
}
SOURCE_TYPES = ("internal", "data_entry_service", "public_info", "direct_posting", "mls")


@dataclass(frozen=True)
class SourcePull:
    source_type: str
    params: dict[str, int]


def source_pulls() -> list[SourcePull]:
    base = {
        "include_internal": 0,
        "include_mls": 0,
        "include_direct_posting": 0,
        "include_data_entry_service": 0,
        "include_public_info": 0,
    }
    mapping = {
        "internal": "include_internal",
        "data_entry_service": "include_data_entry_service",
        "public_info": "include_public_info",
        "direct_posting": "include_direct_posting",
        "mls": "include_mls",
    }
    return [SourcePull(source_type, {**base, mapping[source_type]: 1}) for source_type in SOURCE_TYPES]


def choose_source_type(current: str, incoming: str) -> str:
    return incoming if SOURCE_PRIORITY.get(incoming, 0) > SOURCE_PRIORITY.get(current, 0) else current
