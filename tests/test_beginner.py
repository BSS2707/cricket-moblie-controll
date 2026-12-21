import unittest
from pc_game.physics import Ball
from pc_game.simulation import Simulation


class BeginnerTests(unittest.TestCase):
    def test_missed_stump_is_protected_only_when_enabled(self):
        for protected, expected in ((True, "protected"), (False, "wicket")):
            events=[]
            blade=((5,0,0),(5,0,1))
            sim=Simulation(lambda progress,direction: blade, lambda name,data: events.append((name,data)))
            sim.protect_batter=protected
            sim.deliver()
            sim.ball=Ball((0,.01,.5),(0,-10,0))
            sim.step()
            self.assertEqual(events[-1][1]["result"],expected)
            self.assertEqual(sim.phase,"dead")

    def test_protected_result_is_a_dot(self):
        from pc_game.match import Innings
        innings=Innings()
        self.assertEqual(innings.balls_result("protected"),"Dot ball")
        self.assertEqual((innings.balls,innings.wickets,innings.runs),(1,0,0))


if __name__ == "__main__":
    unittest.main()
