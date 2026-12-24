"""Make the reader small enough for the server: the word table is half of the file, so it goes from 8 bits to 4, in blocks of 32 numbers.

  python scripts/shrink.py model/tuned/model_quantized.onnx OUT.onnx
"""
import sys

import numpy as np
import onnx
from onnx import helper, numpy_helper

m = onnx.load(sys.argv[1])
g = m.graph
init = {t.name: t for t in g.initializer}
name = max((t.name for t in g.initializer if len(t.dims) == 2), key=lambda n: init[n].dims[0] * init[n].dims[1])
gather = next(n for n in g.node if n.op_type == "Gather" and n.input[0] == name)
after = [n for n in g.node if gather.output[0] in n.input]
assert len(after) == 1 and after[0].op_type == "DequantizeLinear", [n.op_type for n in after]
real = after[0]
table, scale = numpy_helper.to_array(init[name]).astype(np.float32), numpy_helper.to_array(init[real.input[1]])
zero = numpy_helper.to_array(init[real.input[2]]).astype(np.float32) if len(real.input) > 2 else 0
table = (table - zero) * scale
rows, width = table.shape
b = table.reshape(rows, width // 32, 32)
low, high = np.minimum(b.min(-1), 0), np.maximum(b.max(-1), 0)
step = np.maximum((high - low) / 15, 1e-9).astype(np.float32)
point = np.clip(np.round(-low / step), 0, 15).astype(np.uint8)
q = np.clip(np.round(b / step[..., None]) + point[..., None], 0, 15).astype(np.uint8)
print("mean error of a number", float(np.abs((q - point[..., None].astype(np.float32)) * step[..., None] - b).mean()), "mean size", float(np.abs(b).mean()))
q, point = q.reshape(-1), point.reshape(-1)
pack = lambda x: (x[::2] | (x[1::2] << 4)).tobytes()  # noqa: E731
new = [helper.make_tensor(name + "_4", onnx.TensorProto.UINT4, [rows, width], pack(q), raw=True), numpy_helper.from_array(step, name + "_step"),
       helper.make_tensor(name + "_zero", onnx.TensorProto.UINT4, [rows, width // 32], pack(point), raw=True)]
node = helper.make_node("GatherBlockQuantized", [name + "_4", gather.input[1], name + "_step", name + "_zero"], [real.output[0]], name="words_4bit", domain="com.microsoft", block_size=32, gather_axis=0, quantize_axis=1)
nodes = [node if n is gather else n for n in g.node if n is not real]
del g.node[:]
g.node.extend(nodes)
keep = [t for t in g.initializer if t.name not in (name, *real.input[1:])]
del g.initializer[:]
g.initializer.extend(keep + new)
if not any(o.domain == "com.microsoft" for o in m.opset_import):
    m.opset_import.append(helper.make_opsetid("com.microsoft", 1))
onnx.save(m, sys.argv[2])

# The recipe: how to build this same file from the published one with numpy alone, so the server needs neither the onnx package nor another download.
import base64  # noqa: E402
import json  # noqa: E402
import zlib  # noqa: E402
from pathlib import Path  # noqa: E402

old, out = Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]).read_bytes()
source = init[name].raw_data
made = {"numbers": pack(q), "step": step.tobytes(), "zero": pack(point)}
known = sorted((out.find(v), len(v), k) for k, v in made.items())
known += [(out.find(t.raw_data), len(t.raw_data), old.find(t.raw_data)) for t in keep if len(t.raw_data) > 500]
parts, at = [], 0
for start, size, what in sorted(known, key=lambda x: x[0]):
    assert start >= at and what != -1
    parts += [["bytes", base64.b64encode(out[at:start]).decode()], [what, size]]
    at = start + size
parts.append(["bytes", base64.b64encode(out[at:]).decode()])
recipe = {"table": [old.find(source), rows, width], "scale": np.atleast_1d(scale).tolist(), "zero": np.atleast_1d(zero).tolist(), "parts": parts}
target = Path(__file__).resolve().parent.parent / "faro/reader.recipe"
target.write_bytes(zlib.compress(json.dumps(recipe).encode(), 9))
print("recipe", target.stat().st_size, "bytes; int type", init[name].data_type)
