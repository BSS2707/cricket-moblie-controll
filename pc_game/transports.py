"""Choose the active controller transport for the game."""
import time
from .network import ControllerServer
from .bluetooth import BluetoothController


class Transports:
    def __init__(self,com=None,port=8765):
        self.wifi=ControllerServer(port=port)
        self.bluetooth=BluetoothController(com) if com else None

    @property
    def port(self): return self.wifi.port

    @property
    def error(self): return self.wifi.error

    def start(self):
        result=self.wifi.start()
        if self.bluetooth: self.bluetooth.start()
        return result

    def snapshot(self):
        wifi=self.wifi.snapshot()
        if wifi[0] and time.monotonic()-wifi[1].received < 1.5:
            return wifi
        if self.bluetooth:
            bt=self.bluetooth.snapshot()
            if bt[0]: return bt
        return wifi

    def hit(self,grade):
        if self.wifi.snapshot()[0]: self.wifi.hit(grade)
        elif self.bluetooth: self.bluetooth.hit(grade)

    def stop(self):
        self.wifi.stop()
        if self.bluetooth: self.bluetooth.stop()
