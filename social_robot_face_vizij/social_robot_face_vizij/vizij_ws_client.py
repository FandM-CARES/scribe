import json
import threading
import time
import websocket


class VizijWsClient:

    def __init__(self, uri="ws://127.0.0.1:9000", reconnect_delay=2.0):
        self._uri = uri
        self._reconnect_delay = reconnect_delay
        self._ws = None
        self._thread = None
        self._running = False
        self._lock = threading.Lock()

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False
        with self._lock:
            if self._ws:
                self._ws.close()
                self._ws = None

    def _run(self):
        while self._running:
            try:
                ws = websocket.WebSocket()
                ws.settimeout(5.0)
                ws.connect(self._uri)
                with self._lock:
                    self._ws = ws
                print(f"  [vizij_ws] connected to {self._uri}")
                while self._running:
                    time.sleep(0.5)
                    try:
                        ws.ping()
                    except Exception:
                        break
            except Exception as e:
                print(f"  [vizij_ws] connection failed: {e}")
            finally:
                with self._lock:
                    if self._ws:
                        self._ws.close()
                        self._ws = None
            if self._running:
                print(f"  [vizij_ws] reconnecting in {self._reconnect_delay}s...")
                time.sleep(self._reconnect_delay)

    def send(self, data: dict):
        with self._lock:
            if self._ws:
                try:
                    self._ws.send(json.dumps(data))
                    return True
                except Exception as e:
                    print(f"  [vizij_ws] send error: {e}")
            return False

    def set_slot_values(self, values: dict[str, dict]):
        print(f"  [vizij_ws] set_slot_values: {list(values.keys())}")
        return self.send({
            "type": "set_slot_values",
            "values": values,
        })

    def invoke_reset(self):
        return self.send({
            "type": "invoke",
            "method": "reset",
            "request_id": f"reset-{time.time_ns()}",
        })
