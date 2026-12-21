"""3D scene shared by the game and rendering smoke tests."""
from pathlib import Path
import panda3d
from panda3d.core import loadPrcFileData, getPluginPath, Filename

# Frozen builds keep Panda display and audio plugins beside the package.
_plugin_dir=Filename.fromOsSpecific(str(Path(panda3d.__file__).resolve().parent))
getPluginPath().appendDirectory(_plugin_dir)
loadPrcFileData("", "load-display pandagl\naudio-library-name p3openal_audio")
loadPrcFileData("", "window-title Real Cricket 3D\nwin-size 1280 720\nframebuffer-multisample 1\nmultisamples 4\nsync-video 1")
from direct.showbase.ShowBase import ShowBase
from .stadium import Stadium, Player, NAVY, GOLD


class Scene(ShowBase):
    def __init__(self, window_type=None):
        super().__init__(windowType=window_type)
        self.disableMouse()
        self.setBackgroundColor(.46,.70,.82,1)
        self.camLens.setFov(55)
        self.camLens.setNearFar(.1, 220)
        self.stadium = Stadium(self.render)
        self.batter = Player(self.stadium.s, self.render,(-.55,0,.07),(.08,.43,.24),True)
        self.bowler = Player(self.stadium.s,self.render,(0,18,.07),(.75,.16,.11))
        self.ball = self.stadium.s.sphere(self.render,(0,18,1.8),(.072,.072,.072),(.65,.035,.025))
        if self.camera:
            self.camera.setPos(4,-8,3.5)
            self.camera.lookAt(0,8,1)
