"""Exercise career screens, persistence, mobile motion and collision feedback."""
import asyncio
import json
import tempfile
from websockets.asyncio.client import connect
from pc_game.game import CricketGame
from pc_game.career import CareerStore


class Task:
    cont="continue"


async def exercise(game,root):
    ui=game.career_ui
    ui.store=CareerStore(root)
    ui.open(1,"dashboard")
    c=ui.career
    for screen in (ui.profile,ui.personal,ui.appearance,ui.roles,ui.ratings,
                   ui.team,ui.team_details,ui.team_colours,lambda:ui.lineup(0),
                   ui.squad,ui.captaincy,ui.training,ui.records,ui.timeline,ui.preferences):
        screen()
    ui.personal()
    ui.entries["name"].enterText("Test Cricketer")
    ui.entries["nickname"].enterText("Test")
    ui.submit()
    assert ui.store.load(1).profile["name"]=="Test Cricketer"
    ui.team_details()
    ui.entries["name"].enterText("Test XI")
    ui.submit()
    assert ui.store.load(1).team["name"]=="Test XI"
    ui.swap(0,11,0); assert 0 not in c.team["xi"]
    ui.swap(0,11,0); assert 0 in c.team["xi"]
    ui.train("Batting practice")
    assert ui.store.load(1).profile["ratings"]["Batting"]==61
    game.career_setup=(1,c,"Trial","career")
    game.begin_career(True)
    assert ui.store.load(1).active
    game.bowl(24,0,4.5,0)
    for _ in range(1000):
        game.sim.step()
        if game.sim.ball.pos[1]<2.1: break
    async with connect(f"ws://127.0.0.1:{game.server.port}") as phone:
        await phone.send(json.dumps({"type":"MOTION_UPDATE","speed":1.2,"direction":0,
                                    "loft":.1,"shot":"Straight Drive","active":True,"swing":1}))
        for _ in range(100):
            if game.server.snapshot()[1].swing==1: break
            await asyncio.sleep(.01)
        game.frame(Task())
        for _ in range(2500):
            game.sim.step()
            if game.sim.phase=="dead": break
        assert game.sim.struck, f"Motion did not produce contact: swing={game.sim.swing}, phase={game.sim.phase}, last={game.last_swing}, connected={game.server.snapshot()[0]}"
        hit=json.loads(await asyncio.wait_for(phone.recv(),3))
        assert hit["type"]=="BAT_HIT"
    assert ui.store.load(1).active
    # Cross a real score threshold through the scoring and announcement path.
    game.celebration_view.clear()
    inn=game.innings[game.innings_index]
    inn.lines["0"]={"runs":48,"balls":30,"out":False}
    inn.striker=0
    game.on_game_event("finish",{"result":"four","position":(0,40,.1),"completed":0})
    assert game.celebration_view.remaining>0
    assert any("HALF-CENTURY" in a for a in c.achievements)
    saved=ui.store.load(1)
    assert saved.active["innings"][0]["lines"]["0"]["runs"]==52
    game.celebration_view.clear()
    game.menu()
    ui.career=saved; ui.slot=1
    game.resume_career(1,saved)
    assert game.innings[0].lines["0"]["runs"]==52
    # Finish a tournament final through the live result and trophy path.
    from pc_game.match import Innings
    saved.tournament_start("World Cup")
    for _ in range(10): saved.tournament_result(True,200,100)
    assert saved.tournament["stage"]=="Final"
    game.career_ui.career=saved
    game.career_kind="tournament"; game.career_format="Trial"
    game.career_order=[True,False]; game.regulation_count=2
    game.innings=[Innings(runs=100),Innings(runs=99,balls=29,wickets=9)]
    game.innings_index=1; game.user_batting=False; game.delivery_bowler=0
    game.career_bowling["over_bowler"]=0
    game.on_game_event("finish",{"result":"wicket","position":(0,0,.5),"completed":0})
    assert "World Cup trophy" in ui.store.load(1).achievements
    assert game.celebration_view.kind=="trophy"


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as root:
        game=CricketGame(window_type="offscreen",controller_port=0)
        try:
            asyncio.run(exercise(game,root))
            print("Career UI, save/resume, mobile motion, contact and milestone passed")
        finally:
            game.server.stop(); game.destroy()
