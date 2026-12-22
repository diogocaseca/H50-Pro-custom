import unittest

from h50console import history
from h50console.store import Store

from .fake import FIXTURES

BLOB = FIXTURES / "clean-record-cloud.json"


@unittest.skipUnless(BLOB.exists(), "10/3 real da nuvem ausente (tests/fixtures/clean-record-cloud.json)")
class CloudHistory(unittest.TestCase):
    def setUp(self):
        self.raw = BLOB.read_text(encoding="utf-8")
        self.store = Store(":memory:")

    def test_dedupes_and_is_idempotent(self):
        res = history.import_records(self.store, self.raw)
        # 40 itens = 21 limpezas únicas (pares repetidos + 2 avulsas); o robô conta 22: a lista é limitada a
        # 40 itens e a limpeza mais antiga já saiu dela
        self.assertEqual((res["records"], res["total_count"]), (21, 22))
        self.assertEqual(len(self.store.cleanings()), 21)
        again = history.import_records(self.store, self.raw)
        self.assertEqual((again["added"], again["updated"]), (0, 0))
        self.assertEqual(len(self.store.cleanings()), 21)

    def test_keeps_app_labels_and_rooms_and_fills_unknown_type(self):
        # o app já conhecia a limpeza das 6h30 de 12/10 (rotina 'Sala intenso', tipo desconhecido)
        stime = 1791797400
        self.store.upsert_cleaning(stime, 4680, 61.73, None, "derived", rooms=[3, 8], raw_label="custom:Sala intenso")
        self.store.upsert_cleaning(1791744511, 420, 3.52, 3, "derived", rooms=[8])
        history.import_records(self.store, self.raw)
        rows = {r["stime"]: r for r in self.store.cleanings()}
        r = rows[stime]
        self.assertEqual((r["sweep_type"], r["raw_label"], r["rooms"], r["source"]), (7, "custom:Sala intenso", [3, 8], "robot"))
        r2 = rows[1791744511]
        self.assertEqual((r2["rooms"], r2["area_m2"], r2["source"]), ([8], 3.52, "robot"))


class PeriodicSync(unittest.TestCase):
    def test_constant_events_do_not_postpone_the_periodic_sync(self):
        import threading
        import time
        from unittest import mock
        from h50console.events import EventBus

        class Service:
            state = "ok"
        bus, stop, done = EventBus(), threading.Event(), threading.Event()
        calls = []

        def sync(*_):
            calls.append(1)
            if len(calls) >= 2:
                done.set()
            return {"added": 0, "updated": 0}
        with mock.patch.object(history, "sync", sync):
            t = history.start_sync(bus, Service(), None, lambda: 42, first_delay=0.1, every=0.1, stop=stop)
            end = time.monotonic() + 5
            while not done.is_set() and time.monotonic() < end:
                bus.publish("state", {"changes": {}})          # o robô manda novidade o tempo todo
                time.sleep(0.01)
            stop.set()
            t.join(5)
        self.assertTrue(done.is_set())


if __name__ == "__main__":
    unittest.main()
