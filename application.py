import base64
import contextlib
import io
from os import environ

from flask import Flask, render_template, request, make_response, send_file

import AppLogic
import Util
from DiagramOptions import DiagramOptions
from DiagramRenderer import DiagramRenderer
from DrawMode import DrawMode
from InputParser import InputParser

app = Flask(__name__)

default_input = '''
branch: feature1
branch: main
branch: feature2

main: 1,2,3,4,5
feature1: 1,2,3
feature2: 1,2

main.2->feature1.1
feature1.3->main.4

main.3->feature2.1
feature2.2->main.4
'''.strip()


def get_image_bytes(input_text: str, draw_mode:DrawMode = DrawMode.NONE, dark_mode_image=False):
    theme = DiagramRenderer.DEFAULT_DARK_MODE_THEME if dark_mode_image else DiagramRenderer.DEFAULT_LIGHT_MODE_THEME
    opts = DiagramOptions(input_text, 'p', draw_mode=draw_mode, theme=theme)
    print(opts)
    p = InputParser()
    diagram = p.parse(input_text)
    return AppLogic.render_options(input_string=input_text, diagram=diagram, diagram_options=opts)

default_encoded_image_data = get_image_bytes(default_input)

def __input_equals(input_str:str, default_str:str):
    input_lines = input_str.splitlines()
    default_lines = default_str.splitlines()

    for i in reversed(range(len(input_lines))):
        if input_lines[i].strip() == '':
            del input_lines[i]

    for i in reversed(range(len(default_lines))):
        if default_lines[i].strip() == '':
            del default_lines[i]

    max_lines = max(len(input_lines), len(default_lines))

    for i in range(max_lines):
        i_line = input_lines[i] if i < len(input_lines) else ''
        d_line = default_lines[i] if i < len(default_lines) else ''
        if i_line != d_line:
            return False
    return True


@app.route('/', methods=['GET'])
def index():

    default_show_commit_ids = False
    default_show_commit_shas = False
    default_dark_mode_image = False

    args = request.args

    user_input = args['user_input'] if 'user_input' in args else ''
    show_commit_ids = Util.get_bool_from_args(args, 'show_commit_ids', default_show_commit_ids)
    show_commit_shas = Util.get_bool_from_args(args, 'show_commit_shas', default_show_commit_shas)
    show_global_ids = Util.get_bool_from_args(args, 'show_global_ids', False)
    dark_mode_image = Util.get_bool_from_args(args, 'dark_mode_image', default_dark_mode_image)

    use_default_image = False
    if len(args) == 0:
        use_default_image = True
        user_input = default_input
        show_commit_ids = True

    draw_mode = AppLogic.build_draw_flags(show_commit_ids, show_commit_shas, show_global_ids)

    input_is_equal = __input_equals(user_input, default_input)

    if input_is_equal and show_commit_ids == default_show_commit_ids and show_commit_shas == default_show_commit_shas and dark_mode_image == default_dark_mode_image:
        use_default_image = True

    if use_default_image:
        print('Using default image')
        image_data = default_encoded_image_data
    else:
        image_data = get_image_bytes(user_input, draw_mode=draw_mode, dark_mode_image=dark_mode_image)
    return render_template('index.html', img_data=image_data, user_input=user_input, show_commit_ids=show_commit_ids, show_commit_shas=show_commit_shas, dark_mode_image=dark_mode_image)

@app.route('/img', methods=['GET'])
def index_img():
    default_show_commit_ids = False
    default_show_commit_shas = False
    default_dark_mode_image = False

    args = request.args

    user_input = args['user_input'] if 'user_input' in args else ''
    show_commit_ids = Util.get_bool_from_args(args, 'show_commit_ids', default_show_commit_ids)
    show_commit_shas = Util.get_bool_from_args(args, 'show_commit_shas', default_show_commit_shas)
    show_global_ids = Util.get_bool_from_args(args, 'show_global_ids', False)
    dark_mode_image = Util.get_bool_from_args(args, 'dark_mode_image', default_dark_mode_image)

    if len(args) == 0:
        user_input = default_input
        show_commit_ids = True

    draw_mode = AppLogic.build_draw_flags(show_commit_ids, show_commit_shas, show_global_ids)

    fn, image_data = get_image_bytes(user_input, draw_mode=draw_mode, dark_mode_image=dark_mode_image)

    print(image_data)

    return send_file(image_data, download_name=fn, mimetype='image/jpg')

@contextlib.contextmanager
def uncloseable(fd):
    """
    Context manager which turns the fd's close operation to no-op for the duration of the context.
    """
    close = fd.close
    fd.close = lambda: None
    yield fd
    fd.close = close

DEFAULT_PORT = 8989

if __name__ == '__main__':
    HOST = environ.get('SERVER_HOST', 'localhost')
    try:
        PORT = int(environ.get('SERVER_PORT', str(DEFAULT_PORT)))
    except ValueError:
        PORT = DEFAULT_PORT
    app.run(HOST, PORT)
