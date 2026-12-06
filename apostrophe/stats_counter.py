import threading

from gi.repository import GLib

from apostrophe.stats_counter_worker import compute_stats


class _SharedStatsWorker:
    """Single daemon thread shared by all StatsCounter instances."""

    def __init__(self):
        self._lock = threading.Condition()
        self._pending = {}
        self._thread = None

    def _ensure_started(self):
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(
                target=self._run,
                name="stats-counter",
                daemon=True,
            )
            self._thread.start()

    def submit(self, counter, seq, text):
        with self._lock:
            self._ensure_started()
            self._pending[id(counter)] = (counter, seq, text)
            self._lock.notify()

    def cancel(self, counter):
        with self._lock:
            self._pending.pop(id(counter), None)

    def _run(self):
        while True:
            with self._lock:
                while not self._pending:
                    self._lock.wait()
                key = next(iter(self._pending))
                counter, seq, text = self._pending.pop(key)

            if counter._stopped:
                continue

            stats = compute_stats(text)
            if not counter._stopped:
                GLib.idle_add(counter._deliver_result, seq, stats)


_SHARED_WORKER = _SharedStatsWorker()


class StatsCounter:
    """Counts characters, words, sentences, paragraphs
    and read time using a shared lightweight background thread."""

    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self._stopped = False
        self._latest_seq = 0

    def count(self, text):
        """Count stats for text, coalescing rapid updates."""
        if self._stopped:
            return

        self._latest_seq += 1
        seq = self._latest_seq
        if not text:
            _SHARED_WORKER.cancel(self)
            GLib.idle_add(self._deliver_result, seq, (0, 0, 0, 0, (0, 0, 0)))
            return

        _SHARED_WORKER.submit(self, seq, text)

    def _deliver_result(self, seq, stats):
        if not self._stopped and seq == self._latest_seq:
            self.callback(stats)
        return GLib.SOURCE_REMOVE

    def stop(self):
        """Stops pending work for this counter."""
        self._stopped = True
        _SHARED_WORKER.cancel(self)
