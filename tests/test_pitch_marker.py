import unittest
from pc_game.physics import delivery
from pc_game.pitch_marker import first_bounce


class PitchMarkerTests(unittest.TestCase):
    def test_prediction_matches_simulation(self):
        for speed,line,length,spin in ((20,0,6.5,0),(24,.2,4.5,8),(30,-.2,2.8,-8)):
            ball=delivery(speed,line,length,spin)
            before=ball.pos
            predicted=first_bounce(ball)
            self.assertEqual(ball.pos,before)
            self.assertFalse(ball.bounced)
            while not ball.bounced:
                ball.step(1/240)
            self.assertEqual(predicted,ball.pos)
            self.assertIsNone(first_bounce(ball))

    def test_lengths_change_marker(self):
        full=first_bounce(delivery(bounce_y=6.5))
        short=first_bounce(delivery(bounce_y=2.8))
        self.assertGreater(full[1],short[1])


if __name__=="__main__": unittest.main()
