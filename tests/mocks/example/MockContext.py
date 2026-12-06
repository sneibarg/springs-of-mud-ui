class MockInput:
    mx = 25
    my = 20
    click = True


class MockContext:
    def __init__(self, graphics):
        self.input = MockInput()
        self.gfx = graphics
