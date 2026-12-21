"""Launch Real Cricket 3D."""
import argparse
import json
from pathlib import Path
import traceback
from .game import CricketGame, SHOTS
from .simulation import Swing

SHOTS_MOBILE=Swing(.8,.8,.1,"Phone shot",True)


def self_test(report_path):
    game=None
    report={}
    try:
        game=CricketGame(window_type="offscreen",controller_port=0)
        game.taskMgr.step()
        game.ui.connection()
        game.window_changed(object())
        if game.overlay!="connection" or not game.ui.connection_status:
            raise AssertionError("Connection screen did not survive a window change")
        if game.qr_texture("ws://127.0.0.1:8765").getXSize()<=0:
            raise AssertionError("QR texture was not created")
        game.graphicsEngine.renderFrame()
        report["render_and_qr"]="passed"
        game.start("practice")
        events=[]
        original=game.sim.event
        def observe(name,data):
            events.append(name)
            original(name,data)
        game.sim.event=observe
        game.sim.deliver()
        for _ in range(1000):
            game.sim.step()
            if game.sim.phase=="dead": break
        if "hit" in events: raise AssertionError("Idle bat contacted ball")
        report["miss"]="passed"
        events.clear()
        game.sim.swing=None
        game.sim.deliver()
        triggered=False
        for _ in range(2000):
            if game.sim.phase=="approach" and game.sim.ball.pos[1]<2.1 and not triggered:
                game.sim.start_swing(SHOTS[1]); triggered=True
            game.sim.step()
            if game.sim.phase=="dead": break
        if events.count("hit")!=1: raise AssertionError("Expected one physical contact")
        report["contact"]="passed"
        for speed in (14,24,30):
            for length in (2.8,4.5,6.5):
                events.clear()
                game.sim.swing=None
                game.sim.deliver(speed,.08,length)
                for _ in range(int((18-length)/speed/game.sim.DT)):
                    game.sim.step()
                if not game.sim.queue_mobile_swing(SHOTS_MOBILE):
                    raise AssertionError(f"Phone swing could not be queued at {speed}, {length}")
                for _ in range(500):
                    game.sim.step()
                    if "hit" in events or game.sim.phase=="dead": break
                if "hit" not in events:
                    raise AssertionError(f"Phone swing missed at {speed}, {length}")
        report["mobile_contact"]="passed"
        report["server"]="passed" if not game.server.error else game.server.error
        if game.server.error: raise RuntimeError(game.server.error)
        report["result"]="passed"
    except Exception:
        report["result"]="failed"
        report["error"]=traceback.format_exc()
    finally:
        if game:
            game.server.stop()
            game.destroy()
        Path(report_path).write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report.get("result")=="passed"


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--ip",help="Address shown in the controller QR code")
    parser.add_argument("--bluetooth-com",help="Windows incoming Bluetooth COM port, e.g. COM7")
    parser.add_argument("--self-test",metavar="REPORT",help="Run an offscreen smoke test and write a JSON report")
    args=parser.parse_args()
    if args.self_test:
        raise SystemExit(0 if self_test(args.self_test) else 1)
    game=CricketGame(args.ip,bluetooth_com=args.bluetooth_com)
    try:
        game.run()
    finally:
        game.server.stop()
        game.destroy()


if __name__=="__main__":
    main()
