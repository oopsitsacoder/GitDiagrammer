import os
from io import BytesIO
from typing import Tuple, Optional

from DiagramOptions import DiagramOptions
from DiagramRenderer import DiagramRenderer
from DrawMode import DrawMode

draw_modes = [DrawMode.SHAS, DrawMode.INTEGER_IDS, DrawMode.GLOBAL_IDS]
themes = [DiagramRenderer.DEFAULT_LIGHT_MODE_THEME, DiagramRenderer.DEFAULT_DARK_MODE_THEME]

def render_options(input_string:str, diagram, diagram_options: DiagramOptions) -> Tuple[str, BytesIO]:
    base_file_name = 'Output'
    ext = 'jpg'

    file_name_parts = [base_file_name, diagram_options.theme.name]

    for dm in draw_modes:
        if dm == DrawMode.NONE:
            continue
        if (diagram_options.draw_mode & dm) == dm:
            file_name_parts.append(dm.name)

    outfile_path = ('_'.join(file_name_parts)) + '.' + ext
    iobytes = BytesIO()
    try:
        r = DiagramRenderer(diagram_options.theme)
        r.render_diagram(diagram, outfile=iobytes, draw_mode=diagram_options.draw_mode)
        iobytes.seek(0)
        copybytes = BytesIO()
        copybytes.seek(0)
        curr_byte = iobytes.read1(1)
        next_byte = iobytes.read1(1)
        print(f'{curr_byte} {next_byte}')

        copybytes.write(curr_byte)
        copybytes.write(next_byte)

        utf8bytes = input_string.encode('utf-8')
        comment_header = bytes([0xff, 0xfe])
        copybytes.write(comment_header)

        total_bytes = len(utf8bytes) + 2
        print(total_bytes)
        len_bytes = total_bytes.to_bytes(2, 'big')
        print(len_bytes)
        copybytes.write(len_bytes)
        copybytes.write(utf8bytes)

        rest_of_image = iobytes.read()
        print(len(rest_of_image))
        copybytes.write(rest_of_image)

        copybytes.seek(0)
        return outfile_path, copybytes
    finally:
        iobytes.close()

def build_draw_flags(draw_ids = False, draw_shas = False, draw_global_ids = False):
    draw_flags = DrawMode.NONE
    if draw_ids:
        draw_flags |= DrawMode.INTEGER_IDS
    if draw_shas:
        draw_flags |= DrawMode.SHAS
    if draw_global_ids:
        draw_flags |= DrawMode.GLOBAL_IDS
    return draw_flags