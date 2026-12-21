"""Local controller transport. The simulation owns all collision decisions."""
import asyncio
import errno
import json
import math
import socket
import threading
import time
import uuid
from dataclasses import dataclass

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed


@dataclass(frozen=True)
class Motion:
    speed: float = 0.
    direction: float = 0.
    loft: float = .1
    shot: str = "Defensive Shot"
    active: bool = False
    swing: int = 0
    received: float = 0.


def parse_motion(obj):
    def bounded(key, lo, hi):
        value = float(obj.get(key,lo))
        if not math.isfinite(value):
            raise ValueError("Non-finite motion")
        return max(lo,min(hi,value))
    return Motion(bounded("speed",0,2),bounded("direction",-1,1),
                  bounded("loft",0,.6),str(obj.get("shot","Straight Drive"))[:32],
                  bool(obj.get("active",False)),int(obj.get("swing",0)),time.monotonic())


def local_address():
    # Ask the operating system which local interface it would use for a route.
    # UDP connect selects a route without sending a packet.
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
            route.connect(("192.0.2.1", 9))
            address = route.getsockname()[0]
            if not address.startswith("127."):
                return address
    except OSError:
        pass
    try:
        addresses = socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET,socket.SOCK_STREAM)
        ips = [entry[4][0] for entry in addresses if not entry[4][0].startswith("127.")]
        return next((ip for ip in ips if ip.startswith(("192.168.","10.","172."))),ips[0] if ips else "127.0.0.1")
    except OSError:
        return "127.0.0.1"


class ControllerServer:
    def __init__(self, host="0.0.0.0", port=8765):
        self.host,self.port = host,port
        self.lock = threading.Lock()
        self.motion = Motion()
        self.connected = False
        self.error = ""
        self.loop = self.stop_event = self.client = None
        self.ready = threading.Event()
        self.thread = None
        self.session = uuid.uuid4().hex
        self.counter = 0

    def start(self):
        self.thread = threading.Thread(target=self._run,daemon=True)
        self.thread.start()
        if not self.ready.wait(8):
            raise RuntimeError("Controller server did not start")
        return not self.error

    def _run(self):
        try:
            asyncio.run(self._serve())
        except Exception as exc:
            self.error = str(exc)
        finally:
            self.ready.set()

    async def _serve(self):
        self.loop = asyncio.get_running_loop()
        self.stop_event = asyncio.Event()
        preferred = self.port
        candidates = [preferred, 0] if preferred else [0]
        for port in candidates:
            try:
                server = await serve(self._handle,self.host,port,max_size=4096)
                break
            except OSError as exc:
                if exc.errno not in (errno.EADDRINUSE, 10048) and getattr(exc, "winerror", None) != 10048:
                    raise
                if not port:
                    raise
        async with server:
            self.port = server.sockets[0].getsockname()[1]
            self.ready.set()
            await self.stop_event.wait()

    async def _handle(self, ws):
        if self.client is not None:
            await ws.close(code=1000,reason="Controller already connected")
            return
        self.client = ws
        with self.lock:
            self.connected = True
            self.motion = Motion()
        try:
            async for raw in ws:
                try:
                    obj = json.loads(raw)
                    if not isinstance(obj,dict):
                        continue
                    if obj.get("type") == "MOTION_UPDATE":
                        motion = parse_motion(obj)
                        with self.lock:
                            self.motion = motion
                    elif obj.get("type") == "PING":
                        await ws.send(json.dumps({"type":"PONG","time":obj.get("time",0)}))
                except (ValueError,TypeError,OverflowError):
                    continue
        except ConnectionClosed:
            pass
        finally:
            self.client = None
            with self.lock:
                self.connected = False
                self.motion = Motion()

    def snapshot(self):
        with self.lock:
            return self.connected,self.motion

    def hit(self, grade):
        """Call only after the simulation has confirmed blade contact."""
        if not self.loop or not self.connected:
            return
        self.counter += 1
        payload = json.dumps({"type":"BAT_HIT","id":f"{self.session}:{self.counter}","grade":grade})
        async def send():
            if self.client:
                try:
                    await self.client.send(payload)
                except ConnectionClosed:
                    pass
        if not self.loop.is_closed():
            asyncio.run_coroutine_threadsafe(send(),self.loop)

    def stop(self):
        if self.loop and self.stop_event and not self.loop.is_closed():
            self.loop.call_soon_threadsafe(self.stop_event.set)
        if self.thread:
            self.thread.join(timeout=5)
