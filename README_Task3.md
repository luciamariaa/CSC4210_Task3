# CSC 4210/6210 Computer Architecture — Task 3
**Processor Design Semester Project — Memory Hierarchy Simulation (SSD -> DRAM -> Cache)**  
**Author:** Lucia Aguirre

## Files
- `task3_memory_hierarchy.py` — main Python program
- `sample_trace_task3.txt` — sample instruction access trace
- `DEMO_SCRIPT_Task3.md` — short video script

## What the program does
This program simulates instruction movement through the memory hierarchy:

`SSD -> DRAM -> L3 -> L2 -> L1 -> CPU`

It supports:
- configurable sizes for SSD, DRAM, L3, L2, and L1
- clock-driven transfers using configurable latencies
- read operations
- write operations with write-back behavior
- FIFO cache replacement when a level is full
- hierarchical movement only (no bypassing)

## Default hierarchy sizes
- SSD = 12 instructions
- DRAM = 8 instructions
- L3 = 6 instructions
- L2 = 4 instructions
- L1 = 2 instructions

## Default latencies
- SSD -> DRAM = 4 cycles
- DRAM -> L3 = 3 cycles
- L3 -> L2 = 2 cycles
- L2 -> L1 = 1 cycle
- L1 -> CPU = 1 cycle

## Run the program
```bash
python3 task3_memory_hierarchy.py --trace sample_trace_task3.txt
```

## Run with custom parameters
```bash
python3 task3_memory_hierarchy.py --trace sample_trace_task3.txt --ssd-size 12 --dram-size 8 --l3-size 6 --l2-size 4 --l1-size 2
```

## Input trace format
Each line must be:
```text
READ I03
WRITE I05
```

## Program output
The program prints:
1. Memory hierarchy configuration
2. Instruction access trace
3. Movement of data across SSD -> DRAM -> L3 -> L2 -> L1 -> CPU
4. Cache hits / misses
5. Final state of each memory level

## What to upload to GitHub
Upload:
- `task3_memory_hierarchy.py`
- `README_Task3.md`
- `sample_trace_task3.txt`
- `DEMO_SCRIPT_Task3.md`

## Demo video
Upload your 1–2 minute demo video to YouTube as **Unlisted** and submit the video link with your GitHub link.
