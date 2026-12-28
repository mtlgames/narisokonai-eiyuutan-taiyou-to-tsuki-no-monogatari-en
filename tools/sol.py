"""sol00.bin tables with known boundaries. Keep undecoded records in their original order."""
import struct
from dataclasses import dataclass

import scr


@dataclass
class Tables:
    names: list[bytes]
    records: bytes
    arg_sizes: tuple[int, ...]
    tail: bytes

    @classmethod
    def unpack(cls, data):
        end = int.from_bytes(data[:3], "little")
        count, = struct.unpack_from("<H", data, 3)
        pos = 5
        names = []
        for _ in range(count):
            size = data[pos]
            names.append(data[pos + 1:pos + 1 + size])
            pos += 1 + size
        if pos != end:
            raise ValueError(f"name table ends at {pos}, expected {end}")
        # The argument table offset comes from the original dump, before any edits.
        return cls(names, data[end:scr.ARG_TABLE_OFFSET], scr.arg_table(data),
                   data[scr.ARG_TABLE_OFFSET + 2 * scr.OPS:])

    def pack(self):
        names = bytearray(struct.pack("<H", len(self.names)))
        for name in self.names:
            names.append(len(name))
            names += name
        return ((3 + len(names)).to_bytes(3, "little") + names + self.records
                + struct.pack(f"<{scr.OPS}h", *self.arg_sizes) + self.tail)
