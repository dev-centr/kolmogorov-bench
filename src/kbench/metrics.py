"""Empirical upper-bound estimators for Kolmogorov complexity of source code."""

from __future__ import annotations

import lzma
import math
import re
import zlib
from collections import Counter
from dataclasses import dataclass

import brotli
import zstandard as zstd

# Minimal representative boilerplate baselines per language so we can measure
# conditional compressed length C(boilerplate + code) - C(boilerplate).
LANGUAGE_BOILERPLATE: dict[str, str] = {
    "c": "#include <stdio.h>\n#include <stdlib.h>\nint main(void) {\n    return 0;\n}\n",
    "cpp": "#include <iostream>\n#include <vector>\nint main() {\n    return 0;\n}\n",
    "rust": "fn main() {\n    println!(\"\");\n}\n",
    "go": "package main\nimport \"fmt\"\nfunc main() {\n    fmt.Println()\n}\n",
    "d": "import std.stdio;\nvoid main() {\n    writeln();\n}\n",
    "java": "public class Main {\n    public static void main(String[] args) {\n    }\n}\n",
    "python": "def main():\n    pass\nif __name__ == '__main__':\n    main()\n",
    "javascript": "function main() {}\nmain();\n",
    "typescript": "function main(): void {}\nmain();\n",
    "haskell": "main :: IO ()\nmain = return ()\n",
    "bend": "def main:\n  return 0\n",
    "uiua": "&p \"\"\n",
}

TOKEN_RE = re.compile(
    r"""
    [A-Za-z_][A-Za-z0-9_]*        # identifiers / keywords
    | 0x[0-9a-fA-F]+              # hex literals
    | \d+(?:\.\d+)?               # numeric literals
    | "(?:\\.|[^"\\])*"           # double-quoted strings
    | '(?:\\.|[^'\\])*'           # single-quoted strings
    | ==|!=|<=|>=|->|=>|::|\+\+|--|&&|\|\|  # common multi-char operators
    | [^\s]                       # single symbols / unicode glyphs (APL/Uiua/Bend)
    """,
    re.VERBOSE,
)

COMMENT_LINE_RE = re.compile(r"^\s*(?://|#|--|;|%)")


@dataclass(slots=True)
class ComplexityResult:
    raw_bytes: int
    raw_chars: int
    non_ws_bytes: int
    loc: int
    sloc: int
    token_count: int
    unique_tokens: int
    halstead_volume: float
    shannon_entropy_bits: float
    zlib_bytes: int
    lzma_bytes: int
    zstd_bytes: int
    brotli_bytes: int
    boilerplate_delta_lzma_bytes: int
    compression_ratio_lzma: float
    compressor_versions: dict[str, str]


def _lzma_raw_len(data: bytes) -> int:
    return len(lzma.compress(data, format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA2, "preset": 9}]))


def _shannon_entropy_bits(data: bytes) -> float:
    if not data:
        return 0.0
    counts = Counter(data)
    n = len(data)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def measure_source(source_code: str, language_slug: str) -> ComplexityResult:
    normalized = source_code.replace("\r\n", "\n").strip("\n") + "\n"
    raw = normalized.encode("utf-8")
    non_ws = "".join(normalized.split()).encode("utf-8")

    lines = normalized.splitlines()
    loc = len(lines)
    sloc = sum(1 for ln in lines if ln.strip() and not COMMENT_LINE_RE.match(ln))

    tokens = TOKEN_RE.findall(normalized)
    token_count = len(tokens)
    unique_tokens = len(set(tokens))
    halstead_volume = (
        token_count * math.log2(unique_tokens) if token_count > 0 and unique_tokens > 1 else 0.0
    )

    shannon_bits = _shannon_entropy_bits(raw)

    # Raw payload lengths (stripping container headers where practical)
    z_obj = zlib.compressobj(level=9, wbits=-15)
    zlib_len = len(z_obj.compress(raw) + z_obj.flush())

    lzma_len = _lzma_raw_len(raw)

    cctx = zstd.ZstdCompressor(level=19, write_content_size=False, write_checksum=False)
    zstd_len = len(cctx.compress(raw))

    brotli_len = len(brotli.compress(raw, quality=11, mode=brotli.MODE_TEXT))

    boilerplate = LANGUAGE_BOILERPLATE.get(language_slug, "").encode("utf-8")
    if boilerplate:
        base_len = _lzma_raw_len(boilerplate)
        joint_len = _lzma_raw_len(boilerplate + b"\n" + raw)
        delta_lzma = max(1, joint_len - base_len)
    else:
        delta_lzma = lzma_len

    ratio_lzma = lzma_len / max(1, len(raw))

    return ComplexityResult(
        raw_bytes=len(raw),
        raw_chars=len(normalized),
        non_ws_bytes=len(non_ws),
        loc=loc,
        sloc=sloc,
        token_count=token_count,
        unique_tokens=unique_tokens,
        halstead_volume=round(halstead_volume, 4),
        shannon_entropy_bits=round(shannon_bits, 4),
        zlib_bytes=zlib_len,
        lzma_bytes=lzma_len,
        zstd_bytes=zstd_len,
        brotli_bytes=brotli_len,
        boilerplate_delta_lzma_bytes=delta_lzma,
        compression_ratio_lzma=round(ratio_lzma, 4),
        compressor_versions={
            "zlib": zlib.ZLIB_VERSION,
            "zstd": zstd.__version__,
            "brotli": brotli.__version__,
            "lzma_format": "RAW_LZMA2_P9",
        },
    )
