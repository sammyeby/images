"""Update the pinned Immich sources before removing orjson from the worker."""

from hashlib import sha256
from pathlib import Path
import sys


def update(name, checksum, replacements):
    path = Path(sys.argv[1]) / name
    source = path.read_bytes()
    if sha256(source).hexdigest() != checksum:
        raise ValueError(f"{path} changed upstream; review the JSON serialization patch")
    text = source.decode()
    for before, after in replacements:
        if before not in text:
            raise ValueError(f"Expected JSON serialization code in {path}")
        text = text.replace(before, after)
    compile(text, str(path), "exec")
    path.write_text(text)


update("main.py", "f82dd11e8c59fb23f991093cede2b9872cc0f2883d81b5b02e49aea5cd81e5fc", [
    ("import orjson\n", ""),
    ("from immich_ml import allocator", "from immich_ml import allocator, json_output"),
    ("ORJSONResponse", "NumpyJSONResponse"),
    ("orjson.dumps(content, option=orjson.OPT_SERIALIZE_NUMPY)", "json_output.dumps(content).encode()"),
])
update("models/transforms.py", "af736a33a66a0fe31e738c18da6bbe0fafa293c6222a17660d564a53cad8d03c", [
    ("import orjson", "from immich_ml import json_output"),
    ("orjson.dumps(arr, option=orjson.OPT_SERIALIZE_NUMPY).decode()", "json_output.dumps(arr)"),
])
update("sessions/rknn/__init__.py", "c6520ea8e9e50d9100ac009d5016b2d09118f2c73b025d1a054ba928fcea8c98", [
    ("from collections.abc import Sequence", "import json\nfrom collections.abc import Sequence"),
    ("import orjson\n", ""),
    ("orjson.loads(", "json.loads("),
])
