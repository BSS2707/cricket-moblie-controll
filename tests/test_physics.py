import unittest
from pc_game.physics import Ball, delivery, swept_hit, rebound, stump_hit


class PhysicsTests(unittest.TestCase):
    def test_bounce(self):
        b = delivery()
        for _ in range(200):
            b.step(1/240)
        self.assertTrue(b.bounced)
        self.assertGreaterEqual(b.pos[2],b.radius)

    def test_contact_and_miss(self):
        blade = ((0,0,.2),(0,0,1))
        self.assertIsNotNone(swept_hit((0,.3,.6),(0,-.3,.6),blade,blade))
        self.assertIsNone(swept_hit((1,.3,.6),(1,-.3,.6),blade,blade))

    def test_moving_blade(self):
        a = ((-1,0,0),(-1,0,1))
        b = ((1,0,0),(1,0,1))
        self.assertIsNotNone(swept_hit((0,0,.5),(0,0,.5),a,b))

    def test_power_and_stumps(self):
        a = Ball((0,0,0),(0,0,0))
        b = Ball((0,0,0),(0,0,0))
        self.assertGreater(rebound(a,.65,1,0,.2)[1],rebound(b,0,.2,0,.2)[1])
        self.assertTrue(stump_hit((0,.2,.5),(0,-.2,.5)))
        self.assertFalse(stump_hit((1,.2,.5),(1,-.2,.5)))


if __name__ == "__main__":
    unittest.main()
