

class FakeApp:
    def __init__(self):
        self.components = []

    def clear_components(self) -> None:
        self.components.clear()

    def add(self, component) -> None:
        self.components.append(component)
