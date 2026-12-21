import tempfile
import unittest
from pc_game.career import Career,CareerStore,MILESTONES,achievements,bowling_milestones
from pc_game.celebrations import Celebrations
from pc_game.career_events import delivery_events
from pc_game.match import Innings
from pc_game.fielding import Field
from pc_game.physics import Ball


def result(n=1,runs=0,wickets=0):
    return {"id":str(n),"runs":runs,"balls":max(1,runs//2),"outs":1,"wickets":wickets,
            "won":True,"format":"T20","innings_scores":[runs]}


class CareerTests(unittest.TestCase):
    def test_creation_training_and_save_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            store=CareerStore(d); c=Career()
            c.profile["name"]="Test Player"; c.team["name"]="Test XI"
            c.train("Power hitting")
            self.assertEqual(c.profile["ratings"]["Power"],61)
            store.save(1,c); c.profile["nickname"]="New"; store.save(1,c)
            self.assertEqual(store.load(1).profile["nickname"],"New")
            store.path(1).write_text("broken",encoding="utf-8")
            self.assertEqual(store.load(1).profile["name"],"Test Player")
            self.assertFalse(store.exists(2))

    def test_progression_and_duplicate_match(self):
        c=Career()
        for key in c.profile["ratings"]: c.profile["ratings"][key]=90
        for n in range(1,80):
            c.record_match(result(n,60,5))
        self.assertEqual(c.level,8)
        self.assertIn("India captaincy",c.captaincy)
        self.assertIn("IPL captaincy",c.captaincy)
        self.assertTrue(c.contracts)
        played=c.played
        c.record_match(result(79,60,5))
        self.assertEqual(c.played,played)
        self.assertEqual(c.fifties,played)

    def test_all_milestones_once(self):
        t=Celebrations()
        previous=0; labels=[]
        for n in MILESTONES:
            labels += [label for kind,label in t.delivery(previous,n,"") if kind=="milestone"]
            previous=n
        self.assertEqual(len(labels),len(MILESTONES))
        self.assertIn("HALF-CENTURY",labels)
        self.assertIn("CENTURY",labels)
        self.assertIn("DOUBLE CENTURY",labels)
        self.assertIn("TRIPLE CENTURY",labels)
        self.assertFalse(t.delivery(0,500,""))
        registry={}
        self.assertIn(("milestone","HALF-CENTURY"),delivery_events(registry,0,0,48,52,"four"))
        self.assertNotIn(("milestone","HALF-CENTURY"),delivery_events(registry,0,0,52,56,"four"))

    def test_bowling_and_trophy(self):
        t=Celebrations()
        self.assertIn(("wicket","1 wicket"),t.bowling(1,True))
        t.bowling(2,True)
        self.assertIn(("wicket","Hat-trick"),t.bowling(3,True))
        self.assertIn("5 wickets",bowling_milestones(5,0))
        c=Career(); c.tournament_start("World Cup")
        for _ in range(9): self.assertIsNone(c.tournament_result(True,200,100))
        self.assertEqual(c.tournament["stage"],"Semi-final")
        self.assertIsNone(c.tournament_result(True,200,100))
        self.assertEqual(c.tournament_result(True,200,100),"World Cup trophy")
        self.assertIsNone(c.tournament_result(True))

    def test_individual_score_and_lineup(self):
        i=Innings(striker=4,partner=5,lineup=[4,5,0,1,2,3,6,7,8,9,10])
        i.record(4); i.record(wicket=True)
        self.assertEqual(i.lines["4"],{"runs":4,"balls":2,"out":True})
        self.assertEqual(i.striker,0)

    def test_catch_and_field_preset(self):
        f=Field(); f.set_preset("Attacking")
        f.age=.3; f.positions=[[0.,0.]]
        b=Ball((0,0,1.2),(0,1,0))
        self.assertEqual(f.step(b,1/240)[0],"caught")
        b.bounced=True
        self.assertEqual(f.step(b,1/240)[0],"fielded")


if __name__=="__main__": unittest.main()
