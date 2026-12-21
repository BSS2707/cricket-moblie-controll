"""Optional Windows Bluetooth SPP incoming COM transport."""
import json
import queue
import threading
import time
import uuid
from .network import Motion, parse_motion


class BluetoothController:
    def __init__(self,port):
        self.port=port
        self.lock=threading.Lock()
        self.stop_event=threading.Event()
        self.out=queue.Queue()
        self.connected=False
        self.motion=Motion()
        self.error=""
        self.thread=None
        self.session=uuid.uuid4().hex
        self.counter=0

    def start(self):
        self.thread=threading.Thread(target=self._run,daemon=True)
        self.thread.start()

    def _run(self):
        try:
            import serial
        except ImportError:
            self.error="Install pyserial for Bluetooth"
            return
        while not self.stop_event.is_set():
            try:
                with serial.serial_for_url(self.port,baudrate=115200,timeout=.1,write_timeout=1) as stream:
                    with self.lock: self.connected=True
                    self.error=""
                    buffer=bytearray()
                    while not self.stop_event.is_set():
                        while True:
                            try: stream.write(self.out.get_nowait())
                            except queue.Empty: break
                        chunk=stream.read(256)
                        buffer.extend(chunk)
                        while b"\n" in buffer:
                            line,_,rest=buffer.partition(b"\n")
                            buffer=bytearray(rest)
                            try:
                                obj=json.loads(line)
                                if obj.get("type")=="MOTION_UPDATE":
                                    motion=parse_motion(obj)
                                    with self.lock: self.motion=motion
                                elif obj.get("type")=="PING":
                                    stream.write((json.dumps({"type":"PONG","time":obj.get("time",0)})+"\n").encode())
                            except (ValueError,TypeError,AttributeError): pass
                        if len(buffer)>4096: buffer.clear()
            except Exception as exc:
                self.error=str(exc)
            finally:
                with self.lock:
                    self.connected=False
                    self.motion=Motion()
                while not self.out.empty():
                    try: self.out.get_nowait()
                    except queue.Empty: break
            self.stop_event.wait(2)

    def snapshot(self):
        with self.lock: return self.connected,self.motion

    def hit(self,grade):
        if self.connected:
            self.counter+=1
            data={"type":"BAT_HIT","id":f"{self.session}:{self.counter}","grade":grade}
            self.out.put((json.dumps(data)+"\n").encode())

    def stop(self):
        self.stop_event.set()
        if self.thread: self.thread.join(timeout=3)
