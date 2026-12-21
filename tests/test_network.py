import asyncio
import json
import socket
import time
import unittest
from websockets.asyncio.client import connect
from pc_game.network import ControllerServer, parse_motion


class NetworkTests(unittest.TestCase):
    def test_occupied_port_uses_available_port(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
            occupied.bind(("127.0.0.1", 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            server = ControllerServer("127.0.0.1", port)
            try:
                self.assertTrue(server.start(), server.error)
                self.assertNotEqual(server.port, port)
            finally:
                server.stop()

    def test_motion_bounds(self):
        self.assertEqual(parse_motion({"speed":9}).speed,2)
        with self.assertRaises(ValueError):
            parse_motion({"speed":"nan"})

    def test_round_trip(self):
        server = ControllerServer("127.0.0.1",0)
        self.assertTrue(server.start(),server.error)
        async def exercise():
            async with connect(f"ws://127.0.0.1:{server.port}") as ws:
                await ws.send(json.dumps({"type":"MOTION_UPDATE","active":True,"speed":1.2,"swing":3}))
                for _ in range(100):
                    if server.snapshot()[1].swing == 3:
                        break
                    await asyncio.sleep(.01)
                self.assertTrue(server.snapshot()[1].active)
                await ws.send(json.dumps({"type":"PING","time":123}))
                self.assertEqual(json.loads(await asyncio.wait_for(ws.recv(),2))["type"],"PONG")
                server.hit("perfect")
                hit = json.loads(await asyncio.wait_for(ws.recv(),2))
                self.assertEqual(hit["type"],"BAT_HIT")
                self.assertEqual(hit["grade"],"perfect")
        try:
            asyncio.run(exercise())
        finally:
            server.stop()


if __name__ == "__main__":
    unittest.main()
