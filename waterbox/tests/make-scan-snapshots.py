#!/usr/bin/env python3
"""Writes four 48K snapshots for the input:scan test: one program that only
ever reads the first keyboard half-row, one that scans all eight, and one
each that only reads a Kempston joystick port (1F) or a Fuller one (7F).

  make-scan-snapshots.py <single-row> <scan> <kempston poll> <fuller poll>

Each machine runs with interrupts off (IFF1 clear in the header, DI in the
code), so no ROM interrupt scan interferes: the only input reads are
the program's own. Run for N frames, the first reports its keyboard read
in no frame - a lag frame is a frame with no keyboard scan (see
InputWasRead in waterbox/cinterface.c) - and the other three in every
frame, there being one port to read for a joystick poll.

A .sna file is a 27-byte register header, the 48K of memory at 4000-FFFF,
and the PC is rescued from the stack: the word at SP. So SP points at a
word holding the entry address, and execution starts there.
"""
import struct
import sys

ENTRY = 0x8000
SP = 0xFF00


def snapshot(code):
    header = bytearray(27)
    # IFF1 (byte 19, bit 2) clear; IM from byte 25; border byte 26.
    header[19] = 0
    header[23] = SP & 0xFF
    header[24] = SP >> 8
    header[25] = 1  # IM 1
    memory = bytearray(0xC000)
    # the code at ENTRY (memory offset ENTRY-4000) and the rescued PC at SP
    memory[ENTRY - 0x4000:ENTRY - 0x4000 + len(code)] = code
    memory[SP - 0x4000] = ENTRY & 0xFF
    memory[SP - 0x4000 + 1] = ENTRY >> 8
    # SP in a snapshot is unstacked on load; the stack itself is never used
    return bytes(header) + bytes(memory)


def main():
    # DI; loop: LD BC,FEFE; IN A,(C); JR loop
    single = bytes([0xF3, 0x01, 0xFE, 0xFE, 0xED, 0x78, 0x18, 0xFC])
    # DI; loop: for each half-row FE FD FB F7 EF DF BF 7F: LD BC,rowFE; IN A,(C); JR loop
    scan = bytearray([0xF3])
    for row in (0xFE, 0xFD, 0xFB, 0xF7, 0xEF, 0xDF, 0xBF, 0x7F):
        scan += bytes([0x01, 0xFE, row, 0xED, 0x78])  # LD BC,rowFE; IN A,(C)
    scan += bytes([0x18, (-(len(scan) - 1) - 2) & 0xFF])  # JR back to the first LD BC
    # DI; loop: IN A,(port); JR loop - the whole poll is the one read
    def joy(port):
        return bytes([0xF3, 0xDB, port, 0x18, 0xFC])
    with open(sys.argv[1], "wb") as f:
        f.write(snapshot(single))
    with open(sys.argv[2], "wb") as f:
        f.write(snapshot(bytes(scan)))
    with open(sys.argv[3], "wb") as f:
        f.write(snapshot(joy(0x1F)))  # Kempston
    with open(sys.argv[4], "wb") as f:
        f.write(snapshot(joy(0x7F)))  # Fuller


if __name__ == "__main__":
    main()
