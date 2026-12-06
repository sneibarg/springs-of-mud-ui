class SpyRenderer:
    def __init__(self):
        self.calls = []

    def draw_button( self, ctx, rect, text, *, hover, base_col, hover_col, border_col ):
        self.calls.append( { "ctx": ctx, "rect": rect, "text": text, "hover": hover, "base_col": base_col, "hover_col": hover_col, "border_col": border_col } )
