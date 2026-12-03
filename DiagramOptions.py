import io

from DiagramRenderer import RenderTheme
from DrawMode import DrawMode


class DiagramOptions:
    def __init__(self, input_text: str, output_dir: str, draw_mode: DrawMode, theme: RenderTheme):
        self.input_txt: str = input_text
        self.output_dir: str = output_dir
        self.draw_mode: DrawMode = draw_mode
        self.theme: RenderTheme = theme

    def __repr__(self):
        return f'{self.draw_mode.name} {self.theme.name}'


