# -*- coding: utf-8 -*-
"""طبقة التخزين — سجل JSON محلي + عدّاد يومي. منفصلة عن التنفيذ."""
import json, os, threading, time

class Ledger:
    def __init__(self, path):
        self.path, self.lock = path, threading.Lock()
        if not os.path.exists(path):
            self._write({"payments": [], "events": []})

    def _read(self):
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def _write(self, d):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)

    def add_payment(self, invoice_id, stars, source, status, note=""):
        rec = {"id": invoice_id, "stars": stars, "source": source,
               "status": status, "note": note, "ts": int(time.time())}
        with self.lock:
            d = self._read(); d["payments"].append(rec); self._write(d)
        return rec

    def add_event(self, kind, text):
        with self.lock:
            d = self._read()
            d["events"].append({"kind": kind, "text": text[:300], "ts": int(time.time())})
            self._write(d)

    def spent_today(self) -> int:
        today = time.strftime("%Y-%m-%d", time.localtime())
        with self.lock:
            d = self._read()
        return sum(p["stars"] for p in d["payments"]
                   if p["status"] == "completed"
                   and time.strftime("%Y-%m-%d", time.localtime(p["ts"])) == today)

    def summary(self) -> str:
        with self.lock:
            d = self._read()
        done = [p for p in d["payments"] if p["status"] == "completed"]
        return (f"مكتملة: {len(done)} | منفقد اليوم: {self.spent_today()} نجمة | "
                f"أحداث مسجلة: {len(d['events'])}")

    def last_payment_id(self) -> str:
        with self.lock:
            d = self._read()
        return d["payments"][-1]["id"] if d["payments"] else ""
