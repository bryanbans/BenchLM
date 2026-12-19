"""Admission for local API requests: bounded, fair across clients, and cancellable.

The engine runs one request per slot. Vulcaris admits that many at once and holds the rest in a
bounded queue. When a slot frees, the next request comes from the client that has waited longest
for a turn, so one client sending many requests cannot starve another. A request that leaves
while it waits, or that an administrator cancels, gives up its place without reaching the engine.
"""

from __future__ import annotations

import itertools
import threading
import time
from collections import OrderedDict, deque
from typing import Callable

MAX_WAITING = 32
MAX_WAITING_PER_CLIENT = 16
MAX_WAIT_S = 600.0


class QueueFull(Exception):
    """The queue has no room. Retry after ``retry_after`` seconds."""

    def __init__(self, message: str, retry_after: int):
        super().__init__(message)
        self.retry_after = retry_after


class Ticket:
    def __init__(self, ident: int, client: str, path: str, model: str | None, streaming: bool, cancel: Callable):
        self.id = ident
        self.client = client
        self.key = client
        self.path = path
        self.model = model
        self.streaming = streaming
        self.queued_at = time.time()
        self.started_at: float | None = None
        self.cancelled_by_admin = False
        self._cancel = cancel
        self.left = threading.Event()

    @property
    def state(self) -> str:
        return "running" if self.started_at is not None else "waiting"

    def to_dict(self, now: float, position: int | None) -> dict:
        return {
            "id": self.id, "client": self.client, "path": self.path, "model": self.model,
            "streaming": self.streaming, "state": self.state, "position": position,
            "waited_s": round((self.started_at or now) - self.queued_at, 2),
            "running_s": round(now - self.started_at, 2) if self.started_at is not None else None,
        }


class Admission:
    """``capacity()`` returns the engine's slot count, or None to admit everything at once."""

    def __init__(self, capacity: Callable[[], int | None], *, max_waiting: int = MAX_WAITING,
                 max_per_client: int = MAX_WAITING_PER_CLIENT, max_wait_s: float = MAX_WAIT_S):
        self.capacity = capacity
        self.max_waiting = max_waiting
        self.max_per_client = max_per_client
        self.max_wait_s = max_wait_s
        self._cond = threading.Condition()
        self._ids = itertools.count(1)
        self._running: dict[int, Ticket] = {}
        self._queues: dict[str, deque[Ticket]] = {}
        # When each client's last request started. The client whose turn was longest ago goes next.
        self._served: OrderedDict[str, float] = OrderedDict()
        self._turns = itertools.count(1)
        self._durations: deque[float] = deque(maxlen=20)
        self.rejected = 0

    def _waiting(self) -> int:
        return sum(len(q) for q in self._queues.values())

    def _limit(self) -> int | None:
        value = self.capacity()
        return None if value is None else max(1, int(value))

    def _turn_order(self) -> list[str]:
        return sorted(self._queues, key=lambda c: (self._served.get(c, 0), self._queues[c][0].id))

    def _promote(self) -> None:
        limit = self._limit()
        while self._queues and (limit is None or len(self._running) < limit):
            client = self._turn_order()[0]
            queue = self._queues[client]
            ticket = queue.popleft()
            if not queue:
                del self._queues[client]
            ticket.started_at = time.time()
            self._running[ticket.id] = ticket
            self._served[client] = next(self._turns)
            self._served.move_to_end(client)
            while len(self._served) > 256:  # forget the clients served longest ago
                self._served.popitem(last=False)
        self._cond.notify_all()

    def retry_after(self) -> int:
        typical = sorted(self._durations)[len(self._durations) // 2] if self._durations else 5.0
        return max(1, min(60, round(typical)))

    def enter(self, client: str, path: str, model: str | None, streaming: bool,
              cancel: Callable, gone: threading.Event, key: str | None = None) -> Ticket | None:
        """Wait for a slot. Return the running ticket, or None if the request left or was cancelled.

        Raises QueueFull when there is no room. ``gone`` is set when the client disconnects.
        ``key`` tells clients apart for fairness; it defaults to the displayed ``client`` name.
        """
        key = key or client
        with self._cond:
            queue = self._queues.get(key)
            limit = self._limit()
            free = not self._queues and (limit is None or len(self._running) < limit)
            if not free and (self._waiting() >= self.max_waiting or (queue and len(queue) >= self.max_per_client)):
                self.rejected += 1
                busy = "Vulcaris's request queue is full" if self._waiting() >= self.max_waiting else \
                    "This client already has the most requests Vulcaris will queue for it"
                raise QueueFull(f"{busy}. Retry shortly.", self.retry_after())
            ticket = Ticket(next(self._ids), client, path, model, streaming, cancel)
            ticket.key = key
            self._queues.setdefault(key, deque()).append(ticket)
            self._promote()
            deadline = time.monotonic() + self.max_wait_s
            while ticket.started_at is None:
                if gone.is_set() or ticket.left.is_set() or time.monotonic() >= deadline:
                    self._drop(ticket)
                    if time.monotonic() >= deadline and not (gone.is_set() or ticket.left.is_set()):
                        raise QueueFull("The request waited too long for the local engine. Retry shortly.",
                                        self.retry_after())
                    return None
                self._cond.wait(0.05)
            return ticket

    def _drop(self, ticket: Ticket) -> None:
        queue = self._queues.get(ticket.key)
        if queue and ticket in queue:
            queue.remove(ticket)
            if not queue:
                del self._queues[ticket.key]
        self._cond.notify_all()

    def leave(self, ticket: Ticket) -> None:
        with self._cond:
            if self._running.pop(ticket.id, None) is not None and ticket.started_at is not None:
                self._durations.append(time.time() - ticket.started_at)
            self._promote()

    def cancel(self, ident: int) -> bool:
        """Cancel a waiting or running request. A running request stops at the engine."""
        with self._cond:
            ticket = self._running.get(ident) or next(
                (t for q in self._queues.values() for t in q if t.id == ident), None)
            if ticket is None:
                return False
            ticket.cancelled_by_admin = True
            ticket.left.set()
            running = ticket.started_at is not None
            self._cond.notify_all()
        if running:
            ticket._cancel()
        return True

    def counts(self) -> tuple[int, int]:
        """Requests admitted and requests waiting."""
        with self._cond:
            return len(self._running), self._waiting()

    def snapshot(self) -> dict:
        now = time.time()
        with self._cond:
            limit = self._limit()
            running = [t.to_dict(now, None) for t in sorted(self._running.values(), key=lambda t: t.started_at)]
            order = []
            # Turn order: one request per client per round, as _promote admits them.
            queues = [list(self._queues[c]) for c in self._turn_order()]
            for depth in range(max((len(q) for q in queues), default=0)):
                order.extend(q[depth] for q in queues if depth < len(q))
            waiting = [t.to_dict(now, i + 1) for i, t in enumerate(order)]
            return {
                "slots": limit, "running": running, "waiting": waiting,
                "max_waiting": self.max_waiting, "max_waiting_per_client": self.max_per_client,
                "rejected": self.rejected,
            }
