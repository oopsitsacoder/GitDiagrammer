import argparse
import datetime
import encodings.utf_8
import os
from io import BytesIO
import shutil

import AppLogic
from DiagramOptions import DiagramOptions
from DiagramRenderer import DiagramRenderer
from DrawMode import DrawMode
from InputParser import InputParser

draw_modes = [DrawMode.SHAS, DrawMode.INTEGER_IDS, DrawMode.GLOBAL_IDS]
themes = [DiagramRenderer.DEFAULT_LIGHT_MODE_THEME, DiagramRenderer.DEFAULT_DARK_MODE_THEME]

def render_options(input_string:str, diagram, diagram_options: DiagramOptions):
    outfile_path = args.outfile

    path_parts = os.path.splitext(outfile_path)
    base_file_name = path_parts[0]
    ext = path_parts[1]

    file_name_parts = [base_file_name, diagram_options.theme.name]

    for dm in draw_modes:
        if dm == DrawMode.NONE:
            continue
        if (diagram_options.draw_mode & dm) == dm:
            file_name_parts.append(dm.name)

    outfile_path = ('_'.join(file_name_parts)) + ext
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

        print(f'*Wrote {outfile_path}')
        with open(outfile_path, 'wb') as of:
            of.write(copybytes.read())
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

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate a git diagram!')
    parser.add_argument('filename', type=argparse.FileType('r'), help='The input file to process')
    parser.add_argument('outdir', type=str, help='The output directory to create')
    parser.add_argument('--draw-ids', action='store_true', help='Draw integer IDs on commits', default=False)
    parser.add_argument('--draw-shas', action='store_true', help='Draw fake SHAs on commits', default=False)
    parser.add_argument('--theme', action='store', help='Theme to use', choices=['light', 'dark'], default='light')
    args = parser.parse_args()
    in_file = args.filename

    try:

        p = InputParser()

        lines = in_file.readlines()
        input_str = '\n'.join(lines)
        diagram = p.parse_from_lines(lines)

        modes_to_draw = list()
        modes_to_draw.append(DrawMode.INTEGER_IDS)

        themes_to_draw = []
        themes_to_draw.append(DiagramRenderer.DEFAULT_LIGHT_MODE_THEME)

        for dm in modes_to_draw:
            for t in themes_to_draw:
                opts = DiagramOptions(args.filename, args.outdir, dm, t)
                dirname = f'Render_{datetime.datetime.now().strftime("%m_%d_%y_%H_%M_%S")}'
                dirpath = os.path.join(opts.output_dir, dirname)
                if not os.path.exists(dirpath):
                    os.mkdir(dirpath)

                print(in_file)
                print(dirpath)

                shutil.copy2(args.filename.name, dirpath)

                fn, fbytes = AppLogic.render_options(input_str, diagram, opts)
                print(fn)
                with open(os.path.join(dirpath, fn), 'wb') as of:
                    of.write(fbytes.read())
        #
        # draw_flags = build_draw_flags(draw_ids=args.draw_ids, draw_shas=args.draw_shas)
        # draw_theme = DiagramRenderer.DEFAULT_LIGHT_MODE_THEME
        # if args.theme == 'dark':
        #     draw_theme = DiagramRenderer.DEFAULT_DARK_MODE_THEME
        # opts = DiagramOptions(args.filename, args.outfile, draw_flags, draw_theme)

        #render_options(opts)
    finally:
        in_file.close()
