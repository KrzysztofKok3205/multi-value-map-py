"""A map abstraction where each key holds a list of values.

Design decisions worth calling out:

* Missing keys are not an error.  ``get`` returns a fresh empty list, and
  ``get_one`` returns ``None``.  Raising ``KeyError`` from ``get`` would
  make the common "collect into buckets" loop need a ``setdefault`` dance,
  which is exactly the manual list management this library removes.

* ``add`` appends.  It never replaces.  Replacing is spelled ``set`` and
  is explicit so a reader can tell at a glance whether a previous value is
  being discarded.

* Removal is by value, not by index.  Removing the first matching value
  keeps call sites simple and avoids index bookkeeping.  ``remove`` returns
  ``True`` when something was removed so callers can branch on it without
  a try/except.

* Iteration order is insertion order for both keys and values, because
  that is what ``dict`` already guarantees and it is the order users
  expect when reading logs or building output.
"""

from __future__ import annotations

from typing import Dict, Iterable, Iterator, List, Mapping, Optional, Tuple, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class MultiValueMap:
    """Map from a key to a list of values.

    The class is deliberately not a ``dict`` subclass.  Subclassing would
    leak the single-value semantics of ``dict`` (``__setitem__``, ``update``)
    into an API where those operations mean something different, and users
    would be surprised by the mismatch.
    """

    def __init__(self, items: Optional[Iterable[Tuple[K, V]]] = None) -> None:
        """Create a map, optionally seeded from an iterable of pairs.

        ``items`` is an iterable of ``(key, value)`` tuples.  Duplicate keys
        accumulate; they do not overwrite.  Passing a ``dict`` is allowed
        and yields a map with one value per key, which is the useful
        behaviour when adapting existing data.
        """
        self._data: Dict[K, List[V]] = {}
        if items is not None:
            if isinstance(items, Mapping):
                for key, value in items.items():
                    self.add(key, value)
            else:
                for key, value in items:
                    self.add(key, value)

    def add(self, key: K, value: V) -> None:
        """Append ``value`` under ``key``, creating the bucket if needed."""
        bucket = self._data.get(key)
        if bucket is None:
            self._data[key] = [value]
        else:
            bucket.append(value)

    def set(self, key: K, values: Iterable[V]) -> None:
        """Replace any existing values for ``key`` with ``values``.

        This is the one operation that discards data, so it is named
        differently from ``add`` to make the discard visible at the call
        site.  An empty iterable leaves an empty bucket behind; that is
        distinguishable from a missing key via ``__contains__``.
        """
        self._data[key] = list(values)

    def get(self, key: K) -> List[V]:
        """Return the values for ``key``, or an empty list if absent.

        A fresh list is returned each call so mutating the result cannot
        corrupt the map.  The cost is one allocation per lookup; that is
        the price of not handing callers a live internal reference.
        """
        bucket = self._data.get(key)
        if bucket is None:
            return []
        return list(bucket)

    def get_one(self, key: K, default: Optional[V] = None) -> Optional[V]:
        """Return the first value for ``key``, or ``default`` if absent.

        Useful when the caller knows a key is logically single-valued and
        does not want to unpack a list just to read it.
        """
        bucket = self._data.get(key)
        if not bucket:
            return default
        return bucket[0]

    def remove(self, key: K, value: V) -> bool:
        """Remove the first occurrence of ``value`` under ``key``.

        Returns ``True`` if a value was removed.  The bucket is deleted
        when it becomes empty so ``__contains__`` reflects the same state
        a plain dict would.  If the key is absent, returns ``False``.
        """
        bucket = self._data.get(key)
        if bucket is None:
            return False
        try:
            bucket.remove(value)
        except ValueError:
            return False
        if not bucket:
            del self._data[key]
        return True

    def remove_all(self, key: K) -> List[V]:
        """Remove ``key`` entirely and return the values that were stored.

        Returning the removed values lets callers drain a bucket and
        process it without a separate ``get`` call, which would otherwise
        require copying the list twice.
        """
        bucket = self._data.pop(key, None)
        if bucket is None:
            return []
        return bucket

    def keys(self) -> List[K]:
        """Return the keys in insertion order as a list."""
        return list(self._data.keys())

    def values(self) -> List[List[V]]:
        """Return a copy of each bucket in key insertion order."""
        return [list(bucket) for bucket in self._data.values()]

    def items(self) -> List[Tuple[K, List[V]]]:
        """Return ``(key, values)`` pairs in key insertion order."""
        return [(key, list(bucket)) for key, bucket in self._data.items()]

    def clear(self) -> None:
        """Remove every key and value."""
        self._data.clear()

    def __contains__(self, key: object) -> bool:
        return key in self._data

    def __len__(self) -> int:
        """Number of keys, not number of values.

        This matches ``dict`` so a MultiValueMap can be used anywhere code
        asks "how many distinct keys are there?".  The number of values is
        available via ``total_values``.
        """
        return len(self._data)

    def __iter__(self) -> Iterator[K]:
        return iter(self._data)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.items()!r})"

    def total_values(self) -> int:
        """Total number of values across all keys."""
        return sum(len(bucket) for bucket in self._data.values())


class OrderedMultiValueMap(MultiValueMap):
    """MultiValueMap whose buckets reject duplicate values.

    The name is about the values, not the key order: keys were already
    ordered.  This variant is for the case where a key is a set of
    distinct tags and adding the same tag twice should be a no-op rather
    than creating a duplicate entry.  The check is linear in the bucket
    size, which is fine for the small buckets this class is meant for;
    a hash-based set would double the memory for no practical gain here.
    """

    def add(self, key: K, value: V) -> None:
        bucket = self._data.get(key)
        if bucket is None:
            self._data[key] = [value]
        elif value not in bucket:
            bucket.append(value)
