"""Starter battery of multi-tier coding challenges and contrasting-paradigm solutions."""

from __future__ import annotations

import hashlib
from typing import Any

from psycopg.types.json import Jsonb

from kbench.db import get_conn

CHALLENGES: list[dict[str, Any]] = [
    {
        "slug": "fizzbuzz",
        "title": "FizzBuzz (1..100)",
        "category": "classic",
        "complexity_tier": 1,
        "rosetta_task": "FizzBuzz",
        "description": "Emit 1..100 replacing multiples of 3 with Fizz, 5 with Buzz, and 15 with FizzBuzz.",
    },
    {
        "slug": "fibonacci",
        "title": "Nth Fibonacci Number",
        "category": "math",
        "complexity_tier": 1,
        "rosetta_task": "Fibonacci_sequence",
        "description": "Compute the nth Fibonacci number cleanly.",
    },
    {
        "slug": "rle-compress",
        "title": "Run-Length Encoding",
        "category": "text",
        "complexity_tier": 2,
        "rosetta_task": "Run-length_encoding",
        "description": "Encode consecutive repeated characters into (count, char) pairs.",
    },
    {
        "slug": "sieve-eratosthenes",
        "title": "Sieve of Eratosthenes",
        "category": "math",
        "complexity_tier": 2,
        "rosetta_task": "Sieve_of_Eratosthenes",
        "description": "Generate all prime numbers up to N using the classic sieve.",
    },
    {
        "slug": "quicksort",
        "title": "Quicksort",
        "category": "algorithms",
        "complexity_tier": 3,
        "rosetta_task": "Sorting_algorithms/Quicksort",
        "description": "Sort a sequence of comparable elements using quicksort.",
    },
    {
        "slug": "parallel-tree-sum",
        "title": "Binary Tree Reduction (Sum)",
        "category": "concurrency",
        "complexity_tier": 3,
        "rosetta_task": None,
        "description": "Generate a balanced binary tree of depth d and sum all leaf values (showcases recursive/parallel substrates like Bend).",
    },
    {
        "slug": "brainfuck-interpreter",
        "title": "Brainfuck Interpreter",
        "category": "compilers",
        "complexity_tier": 4,
        "rosetta_task": "Execute_Brain****",
        "description": "Interpret an arbitrary Brainfuck program over a byte tape with bracket matching.",
    },
]

# Representative idiomatic solutions spanning imperative, systems, functional, array, and interaction-net languages.
SEED_SOLUTIONS: list[dict[str, Any]] = [
    # --- FizzBuzz ---
    {
        "language_slug": "python",
        "challenge_slug": "fizzbuzz",
        "variant": "idiomatic",
        "source_code": (
            "for i in range(1, 101):\n"
            "    s = ('Fizz' if i % 3 == 0 else '') + ('Buzz' if i % 5 == 0 else '')\n"
            "    print(s or i)\n"
        ),
    },
    {
        "language_slug": "d",
        "challenge_slug": "fizzbuzz",
        "variant": "idiomatic",
        "source_code": (
            "import std.stdio, std.conv;\n"
            "void main() {\n"
            "    foreach (i; 1 .. 101) {\n"
            "        string s = (i % 3 == 0 ? \"Fizz\" : \"\") ~ (i % 5 == 0 ? \"Buzz\" : \"\");\n"
            "        writeln(s.length ? s : i.to!string);\n"
            "    }\n"
            "}\n"
        ),
    },
    {
        "language_slug": "rust",
        "challenge_slug": "fizzbuzz",
        "variant": "idiomatic",
        "source_code": (
            "fn main() {\n"
            "    for i in 1..=100 {\n"
            "        match (i % 3, i % 5) {\n"
            "            (0, 0) => println!(\"FizzBuzz\"),\n"
            "            (0, _) => println!(\"Fizz\"),\n"
            "            (_, 0) => println!(\"Buzz\"),\n"
            "            _ => println!(\"{i}\"),\n"
            "        }\n"
            "    }\n"
            "}\n"
        ),
    },
    {
        "language_slug": "c",
        "challenge_slug": "fizzbuzz",
        "variant": "idiomatic",
        "source_code": (
            "#include <stdio.h>\n"
            "int main(void) {\n"
            "    for (int i = 1; i <= 100; ++i) {\n"
            "        if (i % 15 == 0) puts(\"FizzBuzz\");\n"
            "        else if (i % 3 == 0) puts(\"Fizz\");\n"
            "        else if (i % 5 == 0) puts(\"Buzz\");\n"
            "        else printf(\"%d\\n\", i);\n"
            "    }\n"
            "    return 0;\n"
            "}\n"
        ),
    },
    {
        "language_slug": "haskell",
        "challenge_slug": "fizzbuzz",
        "variant": "idiomatic",
        "source_code": (
            "fb :: Int -> String\n"
            "fb n | n `mod` 15 == 0 = \"FizzBuzz\"\n"
            "     | n `mod` 3 == 0  = \"Fizz\"\n"
            "     | n `mod` 5 == 0  = \"Buzz\"\n"
            "     | otherwise       = show n\n"
            "main :: IO ()\n"
            "main = mapM_ (putStrLn . fb) [1..100]\n"
        ),
    },
    {
        "language_slug": "uiua",
        "challenge_slug": "fizzbuzz",
        "variant": "idiomatic",
        "source_code": (
            "≡(&p⍥(□\"FizzBuzz\"|□\"Fizz\"|□\"Buzz\"|°)⟜(+×2=0◿3.=0◿5.)) +1⇡100\n"
        ),
    },
    {
        "language_slug": "bend",
        "challenge_slug": "fizzbuzz",
        "variant": "idiomatic",
        "source_code": (
            "def fizzbuzz(n):\n"
            "  if (n % 15) == 0:\n"
            "    return \"FizzBuzz\"\n"
            "  elif (n % 3) == 0:\n"
            "    return \"Fizz\"\n"
            "  elif (n % 5) == 0:\n"
            "    return \"Buzz\"\n"
            "  else:\n"
            "    return n\n"
            "\n"
            "def main:\n"
            "  bend i = 1:\n"
            "    when i <= 100:\n"
            "      return List/Cons(fizzbuzz(i), fork(i + 1))\n"
            "    else:\n"
            "      return List/Nil\n"
        ),
    },
    # --- Fibonacci ---
    {
        "language_slug": "python",
        "challenge_slug": "fibonacci",
        "variant": "idiomatic",
        "source_code": (
            "def fib(n: int) -> int:\n"
            "    a, b = 0, 1\n"
            "    for _ in range(n):\n"
            "        a, b = b, a + b\n"
            "    return a\n"
        ),
    },
    {
        "language_slug": "d",
        "challenge_slug": "fibonacci",
        "variant": "idiomatic",
        "source_code": (
            "ulong fib(uint n) {\n"
            "    ulong a = 0, b = 1;\n"
            "    foreach (_; 0 .. n) { auto t = a + b; a = b; b = t; }\n"
            "    return a;\n"
            "}\n"
        ),
    },
    {
        "language_slug": "rust",
        "challenge_slug": "fibonacci",
        "variant": "idiomatic",
        "source_code": (
            "fn fib(n: u32) -> u64 {\n"
            "    let (mut a, mut b) = (0u64, 1u64);\n"
            "    for _ in 0..n { (a, b) = (b, a + b); }\n"
            "    a\n"
            "}\n"
        ),
    },
    {
        "language_slug": "c",
        "challenge_slug": "fibonacci",
        "variant": "idiomatic",
        "source_code": (
            "#include <stdint.h>\n"
            "uint64_t fib(unsigned n) {\n"
            "    uint64_t a = 0, b = 1;\n"
            "    for (unsigned i = 0; i < n; ++i) {\n"
            "        uint64_t t = a + b; a = b; b = t;\n"
            "    }\n"
            "    return a;\n"
            "}\n"
        ),
    },
    {
        "language_slug": "haskell",
        "challenge_slug": "fibonacci",
        "variant": "idiomatic",
        "source_code": (
            "fibs :: [Integer]\n"
            "fibs = 0 : 1 : zipWith (+) fibs (tail fibs)\n"
            "fib :: Int -> Integer\n"
            "fib = (fibs !!)\n"
        ),
    },
    {
        "language_slug": "uiua",
        "challenge_slug": "fibonacci",
        "variant": "idiomatic",
        "source_code": (
            "Fib ← ⊢⍥(+⟜:)⊙[0 1]\n"
        ),
    },
    {
        "language_slug": "bend",
        "challenge_slug": "fibonacci",
        "variant": "idiomatic",
        "source_code": (
            "def fib(n):\n"
            "  bend i = n, a = 0, b = 1:\n"
            "    when i > 0:\n"
            "      return fork(i - 1, b, a + b)\n"
            "    else:\n"
            "      return a\n"
        ),
    },
    # --- RLE Compress ---
    {
        "language_slug": "python",
        "challenge_slug": "rle-compress",
        "variant": "idiomatic",
        "source_code": (
            "from itertools import groupby\n"
            "def rle(s: str) -> list[tuple[int, str]]:\n"
            "    return [(sum(1 for _ in g), k) for k, g in groupby(s)]\n"
        ),
    },
    {
        "language_slug": "d",
        "challenge_slug": "rle-compress",
        "variant": "idiomatic",
        "source_code": (
            "import std.algorithm : group;\n"
            "import std.array : array;\n"
            "auto rle(string s) {\n"
            "    return s.group.array;\n"
            "}\n"
        ),
    },
    {
        "language_slug": "rust",
        "challenge_slug": "rle-compress",
        "variant": "idiomatic",
        "source_code": (
            "fn rle(s: &str) -> Vec<(usize, char)> {\n"
            "    let mut out: Vec<(usize, char)> = Vec::new();\n"
            "    for ch in s.chars() {\n"
            "        if let Some(last) = out.last_mut() { if last.1 == ch { last.0 += 1; continue; } }\n"
            "        out.push((1, ch));\n"
            "    }\n"
            "    out\n"
            "}\n"
        ),
    },
    {
        "language_slug": "haskell",
        "challenge_slug": "rle-compress",
        "variant": "idiomatic",
        "source_code": (
            "import Data.List (group)\n"
            "rle :: Eq a => [a] -> [(Int, a)]\n"
            "rle = map (\\g -> (length g, head g)) . group\n"
        ),
    },
    {
        "language_slug": "uiua",
        "challenge_slug": "rle-compress",
        "variant": "idiomatic",
        "source_code": (
            "Rle ← ⊕(⊟⧻.⊢) ⊜□.\n"
        ),
    },
    # --- Sieve of Eratosthenes ---
    {
        "language_slug": "python",
        "challenge_slug": "sieve-eratosthenes",
        "variant": "idiomatic",
        "source_code": (
            "def sieve(n: int) -> list[int]:\n"
            "    p = [True] * (n + 1)\n"
            "    for i in range(2, int(n ** 0.5) + 1):\n"
            "        if p[i]:\n"
            "            p[i*i : n+1 : i] = [False] * (((n - i*i) // i) + 1)\n"
            "    return [i for i in range(2, n + 1) if p[i]]\n"
        ),
    },
    {
        "language_slug": "d",
        "challenge_slug": "sieve-eratosthenes",
        "variant": "idiomatic",
        "source_code": (
            "import std.algorithm, std.range;\n"
            "int[] sieve(int n) {\n"
            "    auto p = new bool[n + 1]; p[] = true;\n"
            "    for (int i = 2; i * i <= n; ++i)\n"
            "        if (p[i]) for (int j = i * i; j <= n; j += i) p[j] = false;\n"
            "    return iota(2, n + 1).filter!(i => p[i]).array;\n"
            "}\n"
        ),
    },
    {
        "language_slug": "rust",
        "challenge_slug": "sieve-eratosthenes",
        "variant": "idiomatic",
        "source_code": (
            "fn sieve(n: usize) -> Vec<usize> {\n"
            "    let mut p = vec![true; n + 1];\n"
            "    let mut i = 2;\n"
            "    while i * i <= n {\n"
            "        if p[i] { for j in (i * i..=n).step_by(i) { p[j] = false; } }\n"
            "        i += 1;\n"
            "    }\n"
            "    (2..=n).filter(|&k| p[k]).collect()\n"
            "}\n"
        ),
    },
    {
        "language_slug": "haskell",
        "challenge_slug": "sieve-eratosthenes",
        "variant": "idiomatic",
        "source_code": (
            "sieve :: Int -> [Int]\n"
            "sieve n = go [2..n]\n"
            "  where\n"
            "    go [] = []\n"
            "    go (p:xs) = p : go [x | x <- xs, x `mod` p /= 0]\n"
        ),
    },
    # --- Quicksort ---
    {
        "language_slug": "python",
        "challenge_slug": "quicksort",
        "variant": "idiomatic",
        "source_code": (
            "def qsort(xs: list[int]) -> list[int]:\n"
            "    if len(xs) <= 1:\n"
            "        return xs\n"
            "    p, *rest = xs\n"
            "    return qsort([x for x in rest if x < p]) + [p] + qsort([x for x in rest if x >= p])\n"
        ),
    },
    {
        "language_slug": "d",
        "challenge_slug": "quicksort",
        "variant": "idiomatic",
        "source_code": (
            "import std.algorithm, std.array;\n"
            "T[] qsort(T)(T[] xs) {\n"
            "    if (xs.length <= 1) return xs;\n"
            "    auto p = xs[0];\n"
            "    return qsort(xs[1..$].filter!(x => x < p).array) ~ [p] ~ qsort(xs[1..$].filter!(x => x >= p).array);\n"
            "}\n"
        ),
    },
    {
        "language_slug": "haskell",
        "challenge_slug": "quicksort",
        "variant": "idiomatic",
        "source_code": (
            "qsort :: Ord a => [a] -> [a]\n"
            "qsort [] = []\n"
            "qsort (p:xs) = qsort [x | x <- xs, x < p] ++ [p] ++ qsort [x | x <- xs, x >= p]\n"
        ),
    },
    {
        "language_slug": "bend",
        "challenge_slug": "quicksort",
        "variant": "idiomatic",
        "source_code": (
            "type Tree:\n"
            "  Leaf\n"
            "  Node { val, ~left, ~right }\n"
            "\n"
            "def sort(xs):\n"
            "  match xs:\n"
            "    case List/Nil:\n"
            "      return Tree/Leaf\n"
            "    case List/Cons:\n"
            "      (lo, hi) = partition(xs.head, xs.tail)\n"
            "      return Tree/Node { val: xs.head, left: sort(lo), right: sort(hi) }\n"
        ),
    },
    # --- Parallel Tree Sum ---
    {
        "language_slug": "bend",
        "challenge_slug": "parallel-tree-sum",
        "variant": "parallel",
        "source_code": (
            "type Tree:\n"
            "  Node { ~left, ~right }\n"
            "  Leaf { val }\n"
            "\n"
            "def gen(d, x):\n"
            "  bend d, x:\n"
            "    when d > 0:\n"
            "      return Tree/Node { left: fork(d - 1, x * 2), right: fork(d - 1, x * 2 + 1) }\n"
            "    else:\n"
            "      return Tree/Leaf { val: x }\n"
            "\n"
            "def sum(t):\n"
            "  fold t:\n"
            "    case Tree/Node:\n"
            "      return t.left + t.right\n"
            "    case Tree/Leaf:\n"
            "      return t.val\n"
            "\n"
            "def main:\n"
            "  return sum(gen(16, 0))\n"
        ),
    },
    {
        "language_slug": "python",
        "challenge_slug": "parallel-tree-sum",
        "variant": "idiomatic",
        "source_code": (
            "from dataclasses import dataclass\n"
            "@dataclass\n"
            "class Node: left: object; right: object\n"
            "def gen(d: int, x: int = 0):\n"
            "    return Node(gen(d - 1, x * 2), gen(d - 1, x * 2 + 1)) if d > 0 else x\n"
            "def tree_sum(t) -> int:\n"
            "    return tree_sum(t.left) + tree_sum(t.right) if isinstance(t, Node) else t\n"
        ),
    },
    {
        "language_slug": "rust",
        "challenge_slug": "parallel-tree-sum",
        "variant": "parallel",
        "source_code": (
            "enum Tree { Leaf(u64), Node(Box<Tree>, Box<Tree>) }\n"
            "fn gen(d: u32, x: u64) -> Tree {\n"
            "    if d == 0 { Tree::Leaf(x) }\n"
            "    else { Tree::Node(Box::new(gen(d - 1, x * 2)), Box::new(gen(d - 1, x * 2 + 1))) }\n"
            "}\n"
            "fn sum(t: &Tree) -> u64 {\n"
            "    match t { Tree::Leaf(v) => *v, Tree::Node(l, r) => sum(l) + sum(r) }\n"
            "}\n"
        ),
    },
    {
        "language_slug": "d",
        "challenge_slug": "parallel-tree-sum",
        "variant": "idiomatic",
        "source_code": (
            "struct Tree { ulong val; Tree* l, r; }\n"
            "Tree* gen(uint d, ulong x = 0) {\n"
            "    return d == 0 ? new Tree(x) : new Tree(0, gen(d - 1, x * 2), gen(d - 1, x * 2 + 1));\n"
            "}\n"
            "ulong sum(const Tree* t) { return t.l ? sum(t.l) + sum(t.r) : t.val; }\n"
        ),
    },
    {
        "language_slug": "haskell",
        "challenge_slug": "parallel-tree-sum",
        "variant": "idiomatic",
        "source_code": (
            "data Tree = Leaf !Integer | Node Tree Tree\n"
            "gen :: Int -> Integer -> Tree\n"
            "gen 0 x = Leaf x\n"
            "gen d x = Node (gen (d - 1) (x * 2)) (gen (d - 1) (x * 2 + 1))\n"
            "tsum :: Tree -> Integer\n"
            "tsum (Leaf v) = v\n"
            "tsum (Node l r) = tsum l + tsum r\n"
        ),
    },
    # --- Brainfuck Interpreter (Tier 4) ---
    {
        "language_slug": "python",
        "challenge_slug": "brainfuck-interpreter",
        "variant": "idiomatic",
        "source_code": (
            "def run_bf(code: str, inp: str = '') -> str:\n"
            "    tape, p, ip, ii, out, stk, jmp = [0] * 30000, 0, 0, 0, [], [], {}\n"
            "    for i, c in enumerate(code):\n"
            "        if c == '[': stk.append(i)\n"
            "        elif c == ']': j = stk.pop(); jmp[i], jmp[j] = j, i\n"
            "    while ip < len(code):\n"
            "        c = code[ip]\n"
            "        if c == '>': p += 1\n"
            "        elif c == '<': p -= 1\n"
            "        elif c == '+': tape[p] = (tape[p] + 1) & 255\n"
            "        elif c == '-': tape[p] = (tape[p] - 1) & 255\n"
            "        elif c == '.': out.append(chr(tape[p]))\n"
            "        elif c == ',': tape[p] = ord(inp[ii]) if ii < len(inp) else 0; ii += 1\n"
            "        elif c == '[' and tape[p] == 0: ip = jmp[ip]\n"
            "        elif c == ']' and tape[p] != 0: ip = jmp[ip]\n"
            "        ip += 1\n"
            "    return ''.join(out)\n"
        ),
    },
    {
        "language_slug": "c",
        "challenge_slug": "brainfuck-interpreter",
        "variant": "idiomatic",
        "source_code": (
            "#include <stdio.h>\n"
            "#include <string.h>\n"
            "void run_bf(const char *code) {\n"
            "    unsigned char tape[30000] = {0}; int p = 0, n = (int)strlen(code);\n"
            "    for (int ip = 0; ip < n; ++ip) {\n"
            "        switch (code[ip]) {\n"
            "            case '>': ++p; break; case '<': --p; break;\n"
            "            case '+': ++tape[p]; break; case '-': --tape[p]; break;\n"
            "            case '.': putchar(tape[p]); break;\n"
            "            case ',': { int ch = getchar(); tape[p] = ch == EOF ? 0 : (unsigned char)ch; break; }\n"
            "            case '[': if (!tape[p]) { for (int d = 1; d; ) { ++ip; d += (code[ip] == '[') - (code[ip] == ']'); } } break;\n"
            "            case ']': if (tape[p]) { for (int d = 1; d; ) { --ip; d += (code[ip] == ']') - (code[ip] == '['); } } break;\n"
            "        }\n"
            "    }\n"
            "}\n"
        ),
    },
    {
        "language_slug": "d",
        "challenge_slug": "brainfuck-interpreter",
        "variant": "idiomatic",
        "source_code": (
            "import std.stdio;\n"
            "void runBf(string code) {\n"
            "    ubyte[30000] tape; size_t p = 0;\n"
            "    for (size_t ip = 0; ip < code.length; ++ip) final switch (code[ip]) {\n"
            "        case '>': ++p; break; case '<': --p; break;\n"
            "        case '+': ++tape[p]; break; case '-': --tape[p]; break;\n"
            "        case '.': write(cast(char)tape[p]); break;\n"
            "        case ',': auto c = getchar(); tape[p] = c == EOF ? 0 : cast(ubyte)c; break;\n"
            "        case '[': if (!tape[p]) { for (int d = 1; d; ) { ++ip; d += (code[ip] == '[') - (code[ip] == ']'); } } break;\n"
            "        case ']': if (tape[p]) { for (int d = 1; d; ) { --ip; d += (code[ip] == ']') - (code[ip] == '['); } } break;\n"
            "    }\n"
            "}\n"
        ),
    },
]


def seed_challenges_and_solutions() -> dict[str, int]:
    challenge_sql = """
        INSERT INTO challenges (slug, title, category, complexity_tier, description, rosetta_task)
        VALUES (%(slug)s, %(title)s, %(category)s, %(complexity_tier)s, %(description)s, %(rosetta_task)s)
        ON CONFLICT (slug) DO UPDATE SET
            title = EXCLUDED.title,
            category = EXCLUDED.category,
            complexity_tier = EXCLUDED.complexity_tier,
            description = EXCLUDED.description,
            rosetta_task = EXCLUDED.rosetta_task;
    """

    solution_sql = """
        INSERT INTO solutions (
            language_slug, challenge_slug, variant, source_origin,
            source_hash, source_code, verified, metadata
        )
        VALUES (
            %(language_slug)s, %(challenge_slug)s, %(variant)s, 'seed',
            %(source_hash)s, %(source_code)s, TRUE, %(metadata)s
        )
        ON CONFLICT (language_slug, challenge_slug, variant, source_hash) DO NOTHING;
    """

    prepared_solutions = []
    for s in SEED_SOLUTIONS:
        digest = hashlib.sha256(s["source_code"].encode("utf-8")).hexdigest()
        prepared_solutions.append(
            {
                **s,
                "source_hash": digest,
                "metadata": Jsonb({"seed_corpus": True}),
            }
        )

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.executemany(challenge_sql, CHALLENGES)
            cur.executemany(solution_sql, prepared_solutions)
        conn.commit()

    return {"challenges": len(CHALLENGES), "solutions": len(prepared_solutions)}
