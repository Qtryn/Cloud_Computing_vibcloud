"""Package a qualified INT8 Lite model and normalization constants in a C++ header."""

import argparse
import hashlib
import json
import math
from pathlib import Path

from vibcloud.core import FEATURE_VERSION


def literal(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite model constant")
    text = repr(number)
    if "." not in text and "e" not in text:
        text += ".0"
    return text + "f"


def export(candidate, destination):
    metadata = json.loads((candidate / "manifest.json").read_text(encoding="utf-8"))
    blob = (candidate / "model.tflite").read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if digest != metadata["sha256"] or len(blob) != metadata["size_bytes"] or blob[4:8] != b"TFL3":
        raise ValueError("invalid Lite model identity")
    if (metadata["feature_version"] != FEATURE_VERSION or len(metadata["mean"]) != 33 or
            len(metadata["std"]) != 33 or any(value <= 0 for value in metadata["std"])):
        raise ValueError("model normalization does not match axis33-v1")
    tensors = (metadata["input_tensor"], metadata["output_tensor"])
    if any(tensor["dtype"] != "int8" or tensor["shape"] != [1, 33] or tensor["scale"] <= 0 or
           type(tensor["zero_point"]) is not int or not -128 <= tensor["zero_point"] <= 127 for tensor in tensors):
        raise ValueError("model requires signed INT8 [1,33] input and output")
    lines = ["#pragma once", "", "#include <cstdint>", "", "namespace vibcloud::candidate {",
             f"inline constexpr char sha256[] = {json.dumps(digest)};",
             f"inline constexpr char feature_version[] = {json.dumps(FEATURE_VERSION)};",
             f"inline constexpr char version[] = {json.dumps(metadata['version'])};",
             f"inline constexpr char dataset_kind[] = {json.dumps(metadata['dataset_kind'])};",
             f"inline constexpr float threshold = {literal(metadata['threshold'])};"]
    for key in ("mean", "std"):
        lines.append(f"inline constexpr float {key}[33] = {{")
        values = metadata[key]
        lines.extend("    " + ", ".join(map(literal, values[i:i + 5])) + "," for i in range(0, len(values), 5))
        lines.append("};")
    for name, tensor in zip(("input", "output"), tensors):
        lines.append(f"inline constexpr float {name}_scale = {literal(tensor['scale'])};")
        lines.append(f"inline constexpr int {name}_zero_point = {tensor['zero_point']};")
    lines.append(f"alignas(16) inline constexpr std::uint8_t model[{len(blob)}] = {{")
    lines.extend("    " + ", ".join(f"0x{value:02x}" for value in blob[i:i + 16]) + ","
                 for i in range(0, len(blob), 16))
    lines.extend(("};", "}  // namespace vibcloud::candidate", ""))
    with destination.open("x", encoding="ascii", newline="\n") as stream:
        stream.write("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        export(args.candidate, args.output)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(1, f"Embedded export failed: {error}\n")
    print(f"Wrote a C++ header to {args.output}")


if __name__ == "__main__":
    main()
