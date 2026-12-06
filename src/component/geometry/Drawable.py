from abc import ABC

class Drawable(ABC):
    """
    Abstract base class for shapes that can be drawn.
    Subclasses should implement at least one drawing method.
    """

    def draw(self, ctx, col: int) -> None:
        """
        Draw the shape. Default implementation calls fill().

        Args:
            ctx: Engine context with gfx attribute
            col: Color to draw with
        """
        self.fill(ctx, col)

    def fill(self, ctx, col: int) -> None:
        """
        Draw a filled version of the shape.

        Args:
            ctx: Engine context with gfx attribute
            col: Color to fill with
        """
        raise NotImplementedError(f"{self.__class__.__name__} does not implement fill()")

    def border(self, ctx, col: int) -> None:
        """
        Draw only the border/outline of the shape.

        Args:
            ctx: Engine context with gfx attribute
            col: Color for the border
        """
        raise NotImplementedError(f"{self.__class__.__name__} does not implement border()")
