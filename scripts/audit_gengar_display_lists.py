"""Audit relocated Gengar display-list calls for cycles and invalid targets."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


SENTINEL = 0x3FFFC


def relocation_chain(data: bytes, head: int) -> list[int]:
    chain: list[int] = []
    seen: set[int] = set()
    cursor = head
    while cursor != SENTINEL:
        if cursor in seen or cursor % 4 or cursor + 4 > len(data):
            raise ValueError(f"bad relocation entry 0x{cursor:X}")
        seen.add(cursor)
        chain.append(cursor)
        cursor = int.from_bytes(data[cursor : cursor + 2], "big") * 4
    return chain


def relocate(data: bytes, head: int) -> bytes:
    result = bytearray(data)
    for offset in relocation_chain(data, head):
        target = int.from_bytes(data[offset + 2 : offset + 4], "big") * 4
        result[offset : offset + 4] = target.to_bytes(4, "big")
    return bytes(result)


def audit(path: Path, head: int, verbose: bool = False) -> int:
    data = relocate(path.read_bytes(), head)
    calls: dict[int, int] = {}
    external_calls: dict[int, int] = {}
    invalid: list[tuple[int, int]] = []
    for offset in range(0, len(data) - 7, 8):
        if data[offset] != 0xDE:
            continue
        raw_target = int.from_bytes(data[offset + 4 : offset + 8], "big")
        segment = raw_target >> 24
        target = raw_target & 0x00FFFFFF
        if segment == 0x0E:
            external_calls[offset] = raw_target
            continue
        if segment != 0:
            invalid.append((offset, raw_target))
            continue
        calls[offset] = target
        if target % 8 or target + 8 > len(data):
            invalid.append((offset, target))

    # A display-list invocation can recurse when its target eventually reaches
    # another DE command through ordinary sequential command execution. Follow
    # both fall-through and call edges until DF terminates a list.
    edges: dict[int, list[int]] = {}
    for offset in range(0, len(data) - 7, 8):
        opcode = data[offset]
        if opcode == 0xDF:
            edges[offset] = []
            continue
        successors = []
        if offset + 8 < len(data):
            successors.append(offset + 8)
        if opcode == 0xDE and offset in calls:
            target = calls[offset]
            if target % 8 == 0 and target + 8 <= len(data):
                successors.append(target)
        edges[offset] = successors

    cycles: set[tuple[int, ...]] = set()
    visiting: list[int] = []
    active: set[int] = set()
    done: set[int] = set()

    def visit(node: int) -> None:
        if node in active:
            start = visiting.index(node)
            cycles.add(tuple(visiting[start:] + [node]))
            return
        if node in done or node not in edges:
            return
        active.add(node)
        visiting.append(node)
        for successor in edges[node]:
            visit(successor)
        visiting.pop()
        active.remove(node)
        done.add(node)

    for call, target in calls.items():
        visit(target)

    print(
        f"{path}: {len(data)} bytes, {len(calls)} local DE calls, "
        f"{len(external_calls)} segment-0E calls"
    )
    if verbose:
        for offset, target in calls.items():
            print(f"  CALL 0x{offset:X} -> 0x{target:X} {data[offset:offset + 8].hex()}")
    for offset, target in invalid:
        print(f"  INVALID 0x{offset:X} -> 0x{target:X}")
    for cycle in sorted(cycles, key=lambda item: (len(item), item)):
        print("  CYCLE " + " -> ".join(f"0x{x:X}" for x in cycle[:16]))
    print(f"invalid={len(invalid)} cycles={len(cycles)}")
    return bool(invalid or cycles)


def main() -> None:
    sys.setrecursionlimit(100_000)
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("head", type=lambda value: int(value, 0))
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    raise SystemExit(audit(args.path, args.head, args.verbose))


if __name__ == "__main__":
    main()
