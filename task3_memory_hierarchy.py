"""
Georgia State University
CSC 4210/6210 Computer Architecture
Spring 2026
Processor Design Semester Project - Task 3
Memory Hierarchy Simulation (SSD -> DRAM -> L3 -> L2 -> L1 -> CPU)

Author: Lucia Aguirre
"""

from __future__ import annotations
import argparse
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple


@dataclass
class MemoryLevel:
    name: str
    capacity: int
    queue: Deque[str] = field(default_factory=deque)
    hits: int = 0
    misses: int = 0

    def contains(self, instr: str) -> bool:
        return instr in self.queue

    def touch(self, instr: str) -> None:
        if instr in self.queue:
            self.queue.remove(instr)
            self.queue.append(instr)

    def insert(self, instr: str) -> Optional[str]:
        if instr in self.queue:
            self.touch(instr)
            return None

        evicted = None
        if len(self.queue) >= self.capacity:
            evicted = self.queue.popleft()   # FIFO replacement policy
        self.queue.append(instr)
        return evicted


class MemoryHierarchySimulator:
    def __init__(
        self,
        ssd_size: int = 12,
        dram_size: int = 8,
        l3_size: int = 6,
        l2_size: int = 4,
        l1_size: int = 2,
        lat_ssd_dram: int = 4,
        lat_dram_l3: int = 3,
        lat_l3_l2: int = 2,
        lat_l2_l1: int = 1,
        lat_l1_cpu: int = 1,
        preload_ssd: Optional[List[str]] = None,
    ):
        if not (ssd_size > dram_size > l3_size > l2_size > l1_size):
            raise ValueError("Sizes must follow SSD > DRAM > L3 > L2 > L1")

        self.levels: Dict[str, MemoryLevel] = {
            "SSD": MemoryLevel("SSD", ssd_size),
            "DRAM": MemoryLevel("DRAM", dram_size),
            "L3": MemoryLevel("L3", l3_size),
            "L2": MemoryLevel("L2", l2_size),
            "L1": MemoryLevel("L1", l1_size),
        }

        self.latency = {
            ("SSD", "DRAM"): lat_ssd_dram,
            ("DRAM", "L3"): lat_dram_l3,
            ("L3", "L2"): lat_l3_l2,
            ("L2", "L1"): lat_l2_l1,
            ("L1", "CPU"): lat_l1_cpu,
            ("L1", "L2"): lat_l2_l1,
            ("L2", "L3"): lat_l3_l2,
            ("L3", "DRAM"): lat_dram_l3,
            ("DRAM", "SSD"): lat_ssd_dram,
        }

        self.clock = 0
        self.trace_log: List[str] = []
        self.movements: List[str] = []

        if preload_ssd is None:
            preload_ssd = [f"I{i:02d}" for i in range(1, ssd_size + 1)]

        if len(preload_ssd) > ssd_size:
            raise ValueError("Too many instructions for SSD preload.")

        for instr in preload_ssd:
            self.levels["SSD"].insert(instr)

    def wait(self, cycles: int, reason: str) -> None:
        for _ in range(cycles):
            self.clock += 1
            self.movements.append(f"Cycle {self.clock}: {reason}")

    def place(self, level_name: str, instr: str) -> None:
        level = self.levels[level_name]
        evicted = level.insert(instr)
        self.movements.append(f"Cycle {self.clock}: {instr} inserted into {level_name}")

        if evicted is not None:
            self.movements.append(
                f"Cycle {self.clock}: {evicted} evicted from {level_name} using FIFO"
            )
            lower = {"L1": "L2", "L2": "L3", "L3": "DRAM", "DRAM": "SSD"}.get(level_name)
            if lower is not None:
                self.transfer(evicted, level_name, lower)

    def transfer(self, instr: str, src: str, dst: str) -> None:
        self.wait(self.latency[(src, dst)], f"Transferring {instr} from {src} to {dst}")
        self.place(dst, instr)

    def bring_to_l1(self, instr: str, start_level: str) -> None:
        path = ["SSD", "DRAM", "L3", "L2", "L1"]
        start_idx = path.index(start_level)
        while start_idx < len(path) - 1:
            self.transfer(instr, path[start_idx], path[start_idx + 1])
            start_idx += 1

    def read(self, instr: str) -> None:
        self.trace_log.append(f"READ {instr}")
        found_at = None

        for name in ["L1", "L2", "L3", "DRAM", "SSD"]:
            level = self.levels[name]
            if level.contains(instr):
                found_at = name
                if name in {"L1", "L2", "L3"}:
                    level.hits += 1
                self.movements.append(f"Cycle {self.clock}: READ request found {instr} in {name}")
                break
            else:
                if name in {"L1", "L2", "L3"}:
                    level.misses += 1

        if found_at is None:
            raise ValueError(f"{instr} not found in hierarchy.")

        if found_at != "L1":
            self.bring_to_l1(instr, found_at)

        self.wait(self.latency[("L1", "CPU")], f"CPU fetched {instr} from L1")

    def write(self, instr: str) -> None:
        self.trace_log.append(f"WRITE {instr}")
        found_at = None

        for name in ["L1", "L2", "L3", "DRAM", "SSD"]:
            if self.levels[name].contains(instr):
                found_at = name
                break

        if found_at is None:
            # new instruction goes into SSD first and then moves upward
            self.place("SSD", instr)
            found_at = "SSD"

        if found_at != "L1":
            self.movements.append(f"Cycle {self.clock}: WRITE request located {instr} in {found_at}")
            self.bring_to_l1(instr, found_at)

        self.wait(self.latency[("L1", "CPU")], f"CPU updated {instr} in L1")
        self.levels["L1"].touch(instr)

        # write-back policy to lower levels
        for src, dst in [("L1", "L2"), ("L2", "L3"), ("L3", "DRAM"), ("DRAM", "SSD")]:
            self.transfer(instr, src, dst)

    def configuration_lines(self) -> List[str]:
        return [
            f"SSD size : {self.levels['SSD'].capacity} instructions",
            f"DRAM size: {self.levels['DRAM'].capacity} instructions",
            f"L3 size  : {self.levels['L3'].capacity} instructions",
            f"L2 size  : {self.levels['L2'].capacity} instructions",
            f"L1 size  : {self.levels['L1'].capacity} instructions",
            f"Latency SSD->DRAM : {self.latency[('SSD', 'DRAM')]} cycles",
            f"Latency DRAM->L3  : {self.latency[('DRAM', 'L3')]} cycles",
            f"Latency L3->L2    : {self.latency[('L3', 'L2')]} cycles",
            f"Latency L2->L1    : {self.latency[('L2', 'L1')]} cycles",
            f"Latency L1->CPU   : {self.latency[('L1', 'CPU')]} cycles",
        ]

    def final_state_lines(self) -> List[str]:
        return [
            f"SSD : {list(self.levels['SSD'].queue)}",
            f"DRAM: {list(self.levels['DRAM'].queue)}",
            f"L3  : {list(self.levels['L3'].queue)}",
            f"L2  : {list(self.levels['L2'].queue)}",
            f"L1  : {list(self.levels['L1'].queue)}",
        ]


def parse_trace(path: str) -> List[Tuple[str, str]]:
    ops: List[Tuple[str, str]] = []
    with open(path, "r", encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) != 2 or parts[0].upper() not in {"READ", "WRITE"}:
                raise ValueError("Each trace line must look like: READ I05 or WRITE I05")
            ops.append((parts[0].upper(), parts[1]))
    return ops


def main() -> None:
    parser = argparse.ArgumentParser(description="Memory Hierarchy Simulation")
    parser.add_argument("--trace", default="sample_trace_task3.txt", help="Path to access trace file")
    parser.add_argument("--ssd-size", type=int, default=12)
    parser.add_argument("--dram-size", type=int, default=8)
    parser.add_argument("--l3-size", type=int, default=6)
    parser.add_argument("--l2-size", type=int, default=4)
    parser.add_argument("--l1-size", type=int, default=2)
    parser.add_argument("--lat-ssd-dram", type=int, default=4)
    parser.add_argument("--lat-dram-l3", type=int, default=3)
    parser.add_argument("--lat-l3-l2", type=int, default=2)
    parser.add_argument("--lat-l2-l1", type=int, default=1)
    parser.add_argument("--lat-l1-cpu", type=int, default=1)
    args = parser.parse_args()

    sim = MemoryHierarchySimulator(
        ssd_size=args.ssd_size,
        dram_size=args.dram_size,
        l3_size=args.l3_size,
        l2_size=args.l2_size,
        l1_size=args.l1_size,
        lat_ssd_dram=args.lat_ssd_dram,
        lat_dram_l3=args.lat_dram_l3,
        lat_l3_l2=args.lat_l3_l2,
        lat_l2_l1=args.lat_l2_l1,
        lat_l1_cpu=args.lat_l1_cpu,
    )

    trace = parse_trace(args.trace)

    print("===== 1) MEMORY HIERARCHY CONFIGURATION =====")
    for line in sim.configuration_lines():
        print(line)

    print("\n===== 2) INSTRUCTION ACCESS TRACE =====")
    for op, instr in trace:
        print(f"{op} {instr}")
        if op == "READ":
            sim.read(instr)
        else:
            sim.write(instr)

    print("\n===== 3) MOVEMENT OF DATA ACROSS LEVELS =====")
    for line in sim.movements:
        print(line)

    print("\n===== 4) CACHE HITS / MISSES =====")
    for name in ["L1", "L2", "L3"]:
        level = sim.levels[name]
        print(f"{name}: hits={level.hits}, misses={level.misses}")

    print("\n===== 5) FINAL STATE OF EACH MEMORY LEVEL =====")
    for line in sim.final_state_lines():
        print(line)

    print(f"\nSimulation finished at clock cycle {sim.clock}.")


if __name__ == "__main__":
    main()
