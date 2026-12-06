class SpyRenderer:
    def __init__(self):
        self.calls = []

    def draw_button( self, ctx, rect, text, *, hover, base_col, hover_col, border_col ):
        self.calls.append( ( "draw_button", (ctx, rect, text), { "hover": hover, "base_col": base_col, "hover_col": hover_col, "border_col": border_col } ) )
