# -*- coding: utf-8 -*-
"""إدارة سجل العمليات المالية في ledger.json."""
import json
import os
import threading
import time


class Ledger:
    def __init__(self, path: str = "ledger.json"):
        self.path = path
        self.lock = threading.Lock()
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.path):
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump({"payments": []}, f, ensure_ascii=False, indent=2)

    def _read(self) -> dict:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict) or not isinstance(data.get("payments"), list):
                return {"payments": []}
            return data
        except Exception:
            return {"payments": []}

    def _write(self, data: dict):
        tmp_path = f"{self.path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, self.path)

    def add_payment(self, ref_id: str, stars: int, source: str, status: str, detail: str):
        record = {
            "id": str(ref_id),
            "ts": int(time.time()),
            "stars": int(stars),
            "source": source,
            "status": status,
            "detail": detail,
        }
        with self.lock:
            data = self._read()
            data["payments"].append(record)
            self._write(data)

    def completed_today(self) -> int:
        today = time.strftime("%Y-%m-%d", time.localtime())
        with self.lock:
            data = self._read()
        return sum(
            1
            for p in data["payments"]
            if p.get("status") == "completed"
            and time.strftime("%Y-%m-%d", time.localtime(p.get("ts", 0))) == today
        )

    def pending_today(self) -> int:
        today = time.strftime("%Y-%m-%d", time.localtime())
        with self.lock:
            data = self._read()
        return sum(
            1
            for p in data["payments"]
            if p.get("status") == "pending_url"
            and time.strftime("%Y-%m-%d", time.localtime(p.get("ts", 0))) == today
        )

    def summary(self) -> str:
        with self.lock:
            data = self._read()
        total = len(data["payments"])
        done = self.completed_today()
        pending = self.pending_today()
        return f"إجمالي السجل: {total} | مكتمل اليوم: {done} | بانتظار الدفع اليوم: {pending}"
