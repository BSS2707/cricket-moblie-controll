import unittest
from pc_game.match import Innings
from pc_game.feedback import Feedback


class MatchTests(unittest.TestCase):
    def test_rotation_and_extras(self):
        i = Innings()
        i.record(1)
        self.assertEqual((i.striker,i.partner),(1,0))
        i.record(1,extra=True)
        self.assertEqual((i.runs,i.balls),(2,1))
        for _ in range(5): i.record()
        self.assertEqual((i.overs,i.striker),("1.0",0))

    def test_wicket_and_boundaries(self):
        i = Innings()
        i.record(4)
        i.record(6)
        i.record(wicket=True)
        self.assertEqual((i.runs,i.wickets,i.fours,i.sixes),(10,1,1,1))

    def test_haptics_only_on_contact(self):
        class Server:
            def __init__(self): self.hits=[]
            def hit(self, grade): self.hits.append(grade)
        s=Server()
        f=Feedback(s,lambda *_: None)
        for event in ("delivery","swing","bounce","finish"):
            f.event(event,{})
        self.assertEqual(s.hits,[])
        f.event("hit",{"grade":"power"})
        self.assertEqual(s.hits,["power"])


if __name__ == "__main__": unittest.main()
