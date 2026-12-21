"""Bridge simulation events to controller haptics and game feedback."""
class Feedback:
    def __init__(self, server, notify):
        self.server = server
        self.notify = notify

    def event(self, name, data):
        if name == "hit":
            self.server.hit(data["grade"])
        self.notify(name,data)
