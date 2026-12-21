"""Serialize model outputs without the native orjson serializer."""

import json
import math

import numpy as np


def json_value(value):
    if isinstance(value, (np.ndarray, np.generic)):
        return json_value(value.tolist())
    if isinstance(value, dict):
        return {key: json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_value(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def dumps(value):
    return json.dumps(json_value(value), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
