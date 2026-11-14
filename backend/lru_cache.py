"""Thread-safe Least Recently Used (LRU) Cache with TTL Expiration.

Syllabus Reference:
- Course 22CCC07: Operating Systems (Virtual Memory & Page Replacement Algorithms - LRU)
- Course 22CCC01: Data Structures (Doubly Linked List + Hash Map O(1) operations)
"""
import time
import threading
from collections import OrderedDict
from typing import TypeVar, Generic, Optional, Any, Dict, Tuple

K = TypeVar('K')
V = TypeVar('V')


class LRUCache(Generic[K, V]):
    """Thread-safe LRU Cache with capacity bounding and optional Time-To-Live (TTL).
    
    Provides O(1) average time complexity for both get() and put() operations,
    using an internal OrderedDict (Hash Table + Doubly Linked List).
    """

    def __init__(self, capacity: int = 256, default_ttl_seconds: Optional[float] = None):
        if capacity <= 0:
            raise ValueError("LRUCache capacity must be greater than 0")
        self.capacity = capacity
        self.default_ttl = default_ttl_seconds
        self._cache: OrderedDict[K, Tuple[V, Optional[float]]] = OrderedDict()
        self._lock = threading.Lock()
        self._hits: int = 0
        self._misses: int = 0
        self._evictions: int = 0

    def get(self, key: K) -> Optional[V]:
        """Retrieve an item by key in O(1) time, updating its recent usage.
        
        Returns:
            The cached value, or None if the key does not exist or has expired.
        """
        now = time.time()
        with self._lock:
            if key not in self._cache:
                self._misses += 1
                return None

            value, expires_at = self._cache[key]
            if expires_at is not None and now > expires_at:
                # Expired page replacement
                del self._cache[key]
                self._evictions += 1
                self._misses += 1
                return None

            # Mark as recently used by moving to the end of the OrderedDict
            self._cache.move_to_end(key)
            self._hits += 1
            return value

    def put(self, key: K, value: V, ttl_seconds: Optional[float] = None) -> None:
        """Insert or update a key-value pair in O(1) time.
        
        If the cache exceeds capacity, the Least Recently Used (LRU) item
        at the head of the OrderedDict is evicted.
        """
        now = time.time()
        effective_ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        expires_at = (now + effective_ttl) if effective_ttl is not None else None

        with self._lock:
            if key in self._cache:
                self._cache[key] = (value, expires_at)
                self._cache.move_to_end(key)
                return

            if len(self._cache) >= self.capacity:
                # Evict the oldest (least recently accessed) element from head
                self._cache.popitem(last=False)
                self._evictions += 1

            self._cache[key] = (value, expires_at)

    def invalidate(self, key: K) -> bool:
        """Remove a specific key from the cache."""
        with self._lock:
            if key in self._cache:
                del self._cache[key]
                return True
            return False

    def clear(self) -> None:
        """Purge all entries from the cache."""
        with self._lock:
            self._cache.clear()

    def stats(self) -> Dict[str, Any]:
        """Return cache performance statistics (hits, misses, hit ratio, evictions)."""
        with self._lock:
            total = self._hits + self._misses
            hit_ratio = (self._hits / total) if total > 0 else 0.0
            return {
                "size": len(self._cache),
                "capacity": self.capacity,
                "hits": self._hits,
                "misses": self._misses,
                "evictions": self._evictions,
                "hit_ratio": round(hit_ratio, 4)
            }

    def __len__(self) -> int:
        with self._lock:
            return len(self._cache)
