# multi-value-map-py

A map where every key holds a list of values, with append, lookup, and removal that manage the list for you.

```python
from multi_value_map_py import MultiValueMap, OrderedMultiValueMap

m = MultiValueMap()
m.add("fruit", "apple")
m.add("fruit", "pear")
m.add("veg", "carrot")

print(m.get("fruit"))        # ['apple', 'pear']
print(m.get_one("veg"))       # 'carrot'
print(m.get("missing"))       # []
print(len(m))                 # 2 keys
print(m.total_values())       # 3 values

m.remove("fruit", "apple")
print(m.get("fruit"))         # ['pear']
print(m.remove_all("fruit"))  # ['pear']

# OrderedMultiValueMap ignores values already present under a key.
tags = OrderedMultiValueMap()
tags.add("post", "python")
tags.add("post", "python")
print(tags.get("post"))       # ['python']
```

## Why this exists

The usual way to build a one-key-many-values structure is a plain `dict` plus a `setdefault(key, []).append(value)` at every call site, and then remembering to check for the key before reading. That works, but the list management leaks into every function that touches the data, and the failure mode of forgetting `setdefault` is a `KeyError` far from the line that caused it.

This library moves the list management inside the object. `add` always appends, `get` always returns a list (empty if the key is absent), and `get_one` covers the common case where a key is logically single-valued. The trade-off is that `get` returns a fresh list on every call rather than a live reference. That costs one allocation per lookup, but it means callers cannot accidentally mutate the map's internal state by appending to the result of `get`. If you need to read without copying, iterate `items()` once and keep the lists you actually need.

## The edge worth knowing about

`remove` removes only the first matching value, not every occurrence. If you added `1` twice under a key and call `remove(key, 1)`, one `1` remains. This is deliberate: removing everything at once is `remove_all(key)`, and having two different operations spelled the same way would be the kind of ambiguity that produces bugs. `remove` returns `True` when it actually removed something, so a loop that drains duplicates can just keep calling it until it returns `False`.

An empty bucket set through `set(key, [])` is still a present key: `key in m` is `True` and `len(m)` counts it. This matches how a plain `dict` treats an empty list value, and it keeps `__contains__` honest about what was explicitly stored.

## Exports

- `MultiValueMap` — the base class. Methods: `add`, `set`, `get`, `get_one`, `remove`, `remove_all`, `keys`, `values`, `items`, `clear`, `total_values`, plus `in`, `len`, and iteration over keys.
- `OrderedMultiValueMap` — subclass whose `add` skips a value already present under that key. `set` still replaces wholesale and does not deduplicate.
