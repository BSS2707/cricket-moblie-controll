"""Render and exercise the actual game without opening a window."""
from pc_game.game import CricketGame, SHOTS
from pc_game.simulation import Simulation

game=CricketGame(window_type="offscreen",controller_port=0)
try:
    game.taskMgr.step()
    game.ui.connection()
    game.graphicsEngine.renderFrame()
    game.start("practice")
    game.bowl(24,0,4.5,0)
    assert not game.pitch_marker.root.isHidden(), "Pitch mark missing"
    for _ in range(1000):
        game.sim.step()
        if game.sim.ball.bounced: break
    assert game.pitch_marker.root.isHidden(), "Pitch mark should disappear on bounce"
    contacts=[]
    original=game.sim.event
    def observe(name,data):
        if name=="hit": contacts.append(data)
        original(name,data)
    game.sim.event=observe
    game.sim.swing=None
    game.sim.deliver(24,0,4.5,0)
    for _ in range(1600):
        game.sim.step()
        if game.sim.phase=="dead": break
    assert not contacts, "An idle bat should leave the delivery"
    for trigger in (1.2,1.5,1.8,2.1,2.4,2.7,3.0):
        game.sim.swing=None
        game.sim.deliver(24,0,4.5,0)
        triggered=False
        for _ in range(1600):
            if game.sim.phase=="approach" and game.sim.ball.pos[1]<trigger and not triggered:
                game.sim.start_swing(SHOTS[1]); triggered=True
            game.sim.step()
            if game.sim.phase=="dead": break
    print("Actual blade contacts across timing trials:",len(contacts))
    assert contacts, "No actual blade contact in timing trials"
    game.taskMgr.step()
    game.graphicsEngine.renderFrame()
    game.win.getScreenshot().write(" .tools/scene.png".strip())
    print("Scene and controller QR rendered")
finally:
    game.server.stop()
    game.destroy()
