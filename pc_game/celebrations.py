"""Celebrations are derived from completed deliveries and unique innings events."""
from .career import achievements, bowling_milestones


class Celebrations:
    def __init__(self):
        self.reset()

    def reset(self):
        self.seen=set()
        self.sixes=0
        self.wicket_streak=0

    def delivery(self,before,after,result,wickets=0):
        events=[]
        if result in ("four","six"):
            events.append(("boundary", "SIX!" if result=="six" else "FOUR!"))
        self.sixes=self.sixes+1 if result=="six" else 0
        if self.sixes>=2:
            events.append(("replay","Consecutive sixes!"))
        for n in achievements(before,after):
            if n in self.seen: continue
            self.seen.add(n)
            label={50:"HALF-CENTURY",100:"CENTURY",200:"DOUBLE CENTURY",
                   300:"TRIPLE CENTURY",500:"HISTORIC INNINGS"}.get(n,f"{n} RUNS")
            events.append(("milestone",label))
        return events

    def bowling(self,wickets,was_wicket,legal=True):
        if not legal: return []
        self.wicket_streak=self.wicket_streak+1 if was_wicket else 0
        return [("wicket",x) for x in bowling_milestones(wickets,self.wicket_streak)] if was_wicket else []
