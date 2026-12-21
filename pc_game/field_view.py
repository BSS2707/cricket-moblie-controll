"""Render the fielders at their simulated positions."""
from .stadium import Player, NAVY


class FieldView:
    def __init__(self,game):
        self.game=game
        self.root=game.render.attachNewNode("fielders")
        self.players=[]
        for i in range(9):
            p=Player(game.stadium.s,self.root,(0,0,0),(.68,.19,.13))
            p.root.flattenStrong()
            self.players.append(p.root)
        self.root.hide()

    def update(self):
        if self.game.mode=="menu":
            self.root.hide(); return
        self.root.show()
        positions=list(self.game.field.positions)+[(0,-1.35)]
        for node,(x,y) in zip(self.players,positions):
            node.setPos(*self.game.canonical((x,y,.07)))
            node.setH(0 if self.game.user_batting else 180)
