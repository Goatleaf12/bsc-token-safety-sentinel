"""ABI helpers + verified function selectors.

Every selector below was verified at build time by computing
keccak256(signature)[:4] and comparing against the expected value
(equivalent to `cast sig`). Never write a selector from memory.
"""
from __future__ import annotations

# Verified selectors (keccak256 of signature, first 4 bytes):
SELECTORS = {
    "token0()": "0x0dfe1681",
    "token1()": "0xd21220a7",
    "getReserves()": "0x0902f1ac",
    "totalSupply()": "0x18160ddd",
    "balanceOf(address)": "0x70a08231",
    "name()": "0x06fdde03",
    "symbol()": "0x95d89b41",
    "decimals()": "0x313ce567",
    "getAmountsOut(uint256,address[])": "0xd06ca61f",
    "getPair(address,address)": "0xe6a43905",
    "owner()": "0x8da5cb5b",
    "factory()": "0xc45a0155",
}

WBNB = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
PANCAKE_V2_FACTORY = "0xca143ce32fe78f1f7019d7d551a6402fc5350c73"
PANCAKE_V2_ROUTER = "0x10ed43c718714eb63d5aa57b78b54704e256024e"
DEAD = "0x000000000000000000000000000000000000dead"
ZERO = "0x0000000000000000000000000000000000000000"


def sel(signature: str) -> str:
    return SELECTORS[signature]


def encode_address(addr: str) -> str:
    """Encode an address as a 32-byte ABI word (hex, no 0x)."""
    a = addr.lower().replace("0x", "")
    if len(a) != 40:
        raise ValueError(f"bad address: {addr}")
    return "0" * 24 + a


def encode_uint256(value: int) -> str:
    return format(value, "064x")


def call_data(signature: str, *encoded_words: str) -> str:
    return SELECTORS[signature] + "".join(encoded_words)


def get_amounts_out_data(amount_in: int, path: list[str]) -> str:
    """Encode getAmountsOut(uint256,address[]) calldata."""
    head = encode_uint256(amount_in) + encode_uint256(0x40)
    tail = encode_uint256(len(path)) + "".join(encode_address(p) for p in path)
    return SELECTORS["getAmountsOut(uint256,address[])"] + head + tail


def _strip0x(data: str) -> str:
    return data[2:] if data.startswith("0x") else data


def decode_uint256(data: str) -> int:
    h = _strip0x(data)
    if len(h) < 64:
        raise ValueError("short uint256 data")
    return int(h[:64], 16)


def decode_address(data: str) -> str:
    h = _strip0x(data)
    if len(h) < 64:
        raise ValueError("short address data")
    return "0x" + h[24:64].lower()


def decode_string(data: str) -> str:
    """Decode an ABI string; falls back to bytes32-style for legacy tokens."""
    h = _strip0x(data)
    if not h:
        return ""
    if len(h) == 64:
        # bytes32 string (e.g. very old tokens): trim trailing NULs.
        raw = bytes.fromhex(h).rstrip(b"\x00")
        return raw.decode("utf-8", errors="replace")
    offset = int(h[:64], 16) * 2
    if offset + 64 > len(h):
        raise ValueError("bad string offset")
    length = int(h[offset:offset + 64], 16)
    start = offset + 64
    raw = bytes.fromhex(h[start:start + length * 2])
    return raw.decode("utf-8", errors="replace")


def decode_reserves(data: str) -> tuple[int, int, int]:
    h = _strip0x(data)
    if len(h) < 192:
        raise ValueError("short reserves data")
    return int(h[0:64], 16), int(h[64:128], 16), int(h[128:192], 16)


def decode_uint256_array(data: str) -> list[int]:
    h = _strip0x(data)
    if len(h) < 128:
        raise ValueError("short array data")
    offset = int(h[:64], 16) * 2
    length = int(h[offset:offset + 64], 16)
    out = []
    pos = offset + 64
    for _ in range(length):
        out.append(int(h[pos:pos + 64], 16))
        pos += 64
    return out
