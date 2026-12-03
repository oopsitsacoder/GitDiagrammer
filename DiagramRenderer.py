import math
import re
import string
from typing import Dict, Tuple, List, Optional

from PIL import Image, ImageDraw, ImageFont, ImageColor

from DataStructures import GitDiagram, Branch, Commit, CommitLinkType
from DrawMode import DrawMode

class Color:
    def __init__(self, imageColor: ImageColor):
        self.imageColor = imageColor

    @staticmethod
    def hsv(h: float, s: float, v: float):
        return Color(ImageColor.getrgb(f'hsv({int(h * 360)},{int(s * 100)}%,{int(v * 100)}%)'))

    @staticmethod
    def greyscale(l:float):
        return Color(ImageColor.getrgb(f'hsv(0,0%,{int(l * 100)}%)'))


class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def add(self, other):
        return Point(self.x + other.x, self.y + other.y)

    def minus(self, other):
        return Point(self.x - other.x, self.y - other.y)

    def times(self, t):
        return Point(self.x * t, self.y * t)

    def __str__(self):
        return self.__repr__()

    def __repr__(self):
        return f'({self.x:.1f},{self.y:.1f})'


class RenderTheme:
    def __init__(self, bg_color: Color, line_color: Color, text_color: Color, outline_color: Color, name:str):
        self.bg_color: Color = bg_color
        self.line_color: Color = line_color
        self.text_color: Color = text_color
        self.line_color: Color = line_color
        self.outline_color: Color = outline_color
        self.name = name


class DiagramRenderer:
    FONT_NAME = 'Inconsolata_ExtraCondensed-Bold.ttf'
    BLACK = Color(ImageColor.getrgb('rgb(0,0,0)'))
    WHITE = Color(ImageColor.getrgb('rgb(255,255,255)'))
    RED = Color(ImageColor.getrgb('rgb(255,0,0)'))
    YELLOW = Color(ImageColor.getrgb('rgb(255,255,0)'))

    DARK_MODE_LIGHT_GREY = Color.greyscale(0.8)
    DARK_MODE_DARK_GREY = Color.greyscale(0.2)

    DEFAULT_LIGHT_MODE_THEME = RenderTheme(bg_color=WHITE, text_color=BLACK, line_color=BLACK, outline_color=BLACK, name="light")
    DEFAULT_DARK_MODE_THEME = RenderTheme(bg_color=DARK_MODE_DARK_GREY, text_color=WHITE, line_color=DARK_MODE_LIGHT_GREY, outline_color=DARK_MODE_LIGHT_GREY, name='dark')

    __DUMMY_TEXT_FOR_HEIGHT_CALC = string.ascii_uppercase + string.ascii_lowercase + string.digits + '/' + '\\' + '_'

    IMAGE_SCALE = 2

    ANTIALIAS_SCALAR = 2

    commit_radius = int(20 * ANTIALIAS_SCALAR * IMAGE_SCALE)
    commit_radius_w_pad = (commit_radius + int(commit_radius * 1/20.0))
    commit_diameter = (commit_radius * int(commit_radius * 2/20.0))
    commit_diameter_w_pad = (commit_radius_w_pad * 2)
    x_pad = int(20 * ANTIALIAS_SCALAR * IMAGE_SCALE)
    y_pad = int(20 * ANTIALIAS_SCALAR * IMAGE_SCALE)
    commit_spacing_x = int(50 * ANTIALIAS_SCALAR * IMAGE_SCALE)
    commit_spacing_y = int(40 * ANTIALIAS_SCALAR * IMAGE_SCALE)

    branch_font_size = int(24 * ANTIALIAS_SCALAR * IMAGE_SCALE)
    commit_sha_font_size = int(16 * ANTIALIAS_SCALAR * IMAGE_SCALE)
    line_width = int(3 * ANTIALIAS_SCALAR * IMAGE_SCALE)

    def __init__(self, render_theme: Optional[RenderTheme] = None):
        self.max_text_width = 0
        self.render_theme = render_theme if render_theme is not None else self.DEFAULT_DARK_MODE_THEME
        self.BRANCH_TEXT_HEIGHT = self.__text_size(DiagramRenderer.__DUMMY_TEXT_FOR_HEIGHT_CALC, DiagramRenderer.branch_font_size)[1]
        self.ID_TEXT_HEIGHT = self.__text_size(DiagramRenderer.__DUMMY_TEXT_FOR_HEIGHT_CALC, DiagramRenderer.commit_sha_font_size)[1]

    def __text_size(self, text, font_size) -> Tuple[float, float]:
        image = Image.new('RGBA', (1000, 1000), (255, 255, 255, 0))
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(DiagramRenderer.FONT_NAME, size=font_size)
        width, height = draw.textsize(text, font=font)
        return width, height

    @staticmethod
    def make_ellipse(center: Point, radius: float) -> Tuple[float, float, float, float]:
        cx = center.x
        cy = center.y
        return cx - radius, cy - radius, cx + radius, cy + radius

    def __draw_commit(self, draw2, commit, loc, color, draw_mode:DrawMode = DrawMode.NONE, highlight=False, sha_length:int=5):
        # loc is the center point

        ellipse = DiagramRenderer.make_ellipse(loc, DiagramRenderer.commit_radius)

        if highlight:
            highlight_ellipse = DiagramRenderer.make_ellipse(loc, DiagramRenderer.commit_radius + DiagramRenderer.line_width)
            draw2.ellipse(highlight_ellipse, fill=DiagramRenderer.YELLOW.imageColor, outline=DiagramRenderer.YELLOW.imageColor)

        #draw2.ellipse(ellipse, fill=DiagramRenderer.BLACK.imageColor)
        ellipse = DiagramRenderer.make_ellipse(loc, DiagramRenderer.commit_radius)
        draw2.ellipse(ellipse, outline=None, fill=self.render_theme.outline_color.imageColor)
        ellipse = DiagramRenderer.make_ellipse(loc, DiagramRenderer.commit_radius - DiagramRenderer.line_width)
        draw2.ellipse(ellipse, outline=None, fill=color.imageColor)

        if draw_mode != DrawMode.NONE:
            # Draw the integer id
            texts = []

            if (draw_mode & DrawMode.INTEGER_IDS) == DrawMode.INTEGER_IDS:
                texts.append(str(commit.integer_id))
            if (draw_mode & DrawMode.SHAS) == DrawMode.SHAS:
                texts.append(str(commit.sha)[:sha_length])
            if (draw_mode & DrawMode.GLOBAL_IDS) == DrawMode.GLOBAL_IDS:
                texts.append(str(commit.global_id))

            text = '/'.join(texts)

            (text_w, text_h) = self.__text_size(text, DiagramRenderer.commit_sha_font_size)
            x_offset = (text_w / 2.0)
            x = int(loc.x - x_offset)
            y = int(loc.y + DiagramRenderer.commit_radius)
            font = ImageFont.truetype(DiagramRenderer.FONT_NAME, size=DiagramRenderer.commit_sha_font_size)
            draw2.text(xy=(x, y), text=text, fill=self.render_theme.text_color.imageColor, font=font)

    def __calculate_branch_commits_size(self, branch: Branch, draw_ids: bool):
        commits = branch.commits()
        max_depth = max(map(lambda c: c.depth, commits)) if len(commits) > 0 else 0
        commit_size_x = (max_depth * DiagramRenderer.commit_diameter_w_pad) + (DiagramRenderer.commit_spacing_x * (max_depth - 1))
        commit_size_y = DiagramRenderer.commit_diameter_w_pad

        if draw_ids:
            commit_size_y += self.ID_TEXT_HEIGHT + 2

        return commit_size_x, commit_size_y

    @staticmethod
    def get_distinct_colors(color_count: int):
        colors = []
        if color_count != 0:
            for i in range(color_count):
                ii = (i + (color_count/2)) % color_count
                hue = float(ii) / color_count
                color = Color.hsv(hue, 0.25, 0.8)
                colors.append(color)
        return colors

    def draw_line(self, draw, start: Point, end: Point, stroke_style=None, color: Optional[Color] = None):
        points = []
        points.append(start)

        midpoint_x = (start.x + end.x) / 2.0
        midpoint_y = (start.y + end.y) / 2.0

        points.append(Point(midpoint_x, midpoint_y))
        points.append(Point(midpoint_x, midpoint_y))

        points.append(end)

        self.draw_curve(draw, points, stroke_style, color)

    def draw_curve(self, draw, control_points: List[Point], stroke_style=None, color: Optional[Color] = None):

        dash_width = DiagramRenderer.line_width * 3
        dot_width = DiagramRenderer.line_width

        solid = [0]
        dash_dict = dict()
        dash_dict['-'] = solid
        dash_dict['--'] = [dash_width, dash_width]
        dash_dict['-.'] = [dash_width, dot_width]
        dash_dict['.-'] = [dash_width, dash_width, dot_width]
        dash_dict['..'] = [dot_width, dot_width]

        if stroke_style is None or stroke_style not in dash_dict:
            stroke_style = '-'
        arr = dash_dict[stroke_style]

        if color is None:
            color = self.render_theme.line_color

        def bezier_curve(control_points, number_of_curve_points):
            return [
                bezier_point(control_points, t)
                for t in (
                    i / (number_of_curve_points - 1) for i in range(number_of_curve_points)
                )
            ]

        def bezier_point(control_points, t):
            if len(control_points) == 1:
                result, = control_points
                return result
            control_linestring = zip(control_points[:-1], control_points[1:])
            return bezier_point([p1.times(1 - t).add(p2.times(t)) for p1, p2 in control_linestring], t)

        def draw_segment(a, b):
            ellipse = DiagramRenderer.make_ellipse(Point(a.x, a.y), int(DiagramRenderer.line_width / 2 * 0.95))
            draw.ellipse(ellipse, fill=color.imageColor, outline=None)
            draw.line(xy=(a.x, a.y, b.x, b.y), fill=color.imageColor, width=DiagramRenderer.line_width, joint="curve")

        def point_dist(a, b):
            xdiff = b.x - a.x
            ydiff = b.y - a.y
            dist = math.sqrt((xdiff * xdiff) + (ydiff * ydiff))
            return dist

        t_step = 0.001
        prev_t = 0
        t = t_step
        linear_dist = 0
        drawing = True
        dash_index = 0
        while t <= 1:
            prev_point = bezier_point(control_points, prev_t)
            curr_point = bezier_point(control_points, t)
            dist = point_dist(prev_point, curr_point)
            linear_dist += dist

            if drawing:
                draw_segment(prev_point, curr_point)

            if len(arr) > 1 and linear_dist > arr[dash_index]:
                linear_dist = 0
                dash_index = (dash_index + 1) % len(arr)
                drawing = not drawing

            prev_t = t
            t += t_step

    def get_branch_color_map(self, branches) -> Dict[Branch, Tuple[bool, Color]]:
        branch_colors_map = dict()
        branches = list(branches)
        colors = DiagramRenderer.get_distinct_colors(max(5, len(branches)))
        for i in range(len(branches)):
            branch = branches[i]
            color = colors[i]
            is_overriden = False
            if branch.color_str is not None:
                override_color = DiagramRenderer.try_parse_color(branch.color_str)
                if override_color is not None:
                    color = override_color
                    is_overriden = True
            branch_colors_map[branch] = (is_overriden, color)
        return branch_colors_map

    def render_diagram(self, git_diagram: GitDiagram, outfile, draw_mode:DrawMode):
        max_text_width = self.__calculate_max_text_width(git_diagram)

        branch_xys, commit_xys, extents = self.__layout_diagram(git_diagram, draw_mode != DrawMode.NONE, max_text_width)

        keys = list(commit_xys.keys())
        keys.sort(key=lambda k: (commit_xys[k].x, commit_xys[k].y))
        i = 1
        for k in keys:
            k.global_id = i
            i+=1

        max_commit_x = None
        for cxy in commit_xys:
            p = commit_xys[cxy]
            if max_commit_x is None or p.x > max_commit_x:
                max_commit_x = p.x

        sha_length = 4

        def are_unique_for_length(sha_len):
            unique_set = set()
            for c in commit_xys:
                small_sha = str(c.sha)[:sha_len]
                if small_sha in unique_set:
                    return False
                unique_set.add(small_sha)
            return True

        while not are_unique_for_length(sha_length):
            sha_length += 1

        image_size_x = int(extents[0])
        image_size_y = int(extents[1])

        if image_size_x <= 0:
            raise Exception(f"Image X size {image_size_x} <= 0")

        if image_size_y <= 0:
            raise Exception(f"Image Y size {image_size_y} <= 0")

        branch_color_map = self.get_branch_color_map(git_diagram.branches())

        image = Image.new('RGBA', (image_size_x, image_size_y), self.render_theme.bg_color.imageColor)
        draw = ImageDraw.Draw(image)

        def get_commit_loc(com) -> Point:
            return commit_xys[com]

        for branch in git_diagram.branches():

            is_branch_color_overriden, branch_color = branch_color_map[branch]

            line_color = self.render_theme.line_color
            if is_branch_color_overriden:
                line_color = branch_color

            bx, by, bw, bh = branch_xys[branch]
            (text_w, text_h) = self.__text_size(branch.name, DiagramRenderer.branch_font_size)

            if not branch.hidden:
                xy = (DiagramRenderer.x_pad, int(by + text_h / 2.0))
                font = ImageFont.truetype(DiagramRenderer.FONT_NAME, size=DiagramRenderer.branch_font_size)
                print(f'Drawing text \"{branch.name}\" at {xy}')
                draw.text(xy=xy, text=branch.name, fill=self.render_theme.text_color.imageColor, font=font)

            if branch.leading_line:
                start = self.__commit_info_loc(max_text_width, by, 0)
                start = Point(max_text_width - DiagramRenderer.commit_radius, start.y)
                if len(branch.commits_by_int_id) > 0:
                    min_depth = None
                    min_depth_commit = None
                    for c in branch.commits():
                        if min_depth is None or c.depth < min_depth:
                            min_depth = c.depth
                            min_depth_commit = c

                    first_commit_loc = get_commit_loc(min_depth_commit)
                    end = first_commit_loc.minus(Point(DiagramRenderer.commit_radius, 0))
                else:
                    end = self.__commit_info_loc(max_text_width, by, 1)
                print(f'Leading line: {start}->{end}')
                if not branch.hidden:
                    self.draw_line(draw, start, end, color=line_color)

            if branch.trailing_line:
                end = self.__commit_info_loc(max_text_width, by, 0)
                end = Point(max_commit_x + DiagramRenderer.commit_radius, end.y)
                if len(branch.commits_by_int_id) > 0:
                    max_depth = None
                    max_depth_commit = None
                    for c in branch.commits():
                        if max_depth is None or c.depth > max_depth:
                            max_depth = c.depth
                            max_depth_commit = c

                    first_commit_loc = get_commit_loc(max_depth_commit)
                    start = first_commit_loc.add(Point(DiagramRenderer.commit_radius, 0))
                else:
                    start = self.__commit_info_loc(max_text_width, by, 0)

                print(f'Trailing line: {start}->{end}')
                if not branch.hidden:
                    self.draw_line(draw, start, end, color=line_color)

            for commit_index in branch.commits_by_int_id:
                commit = branch.commits_by_int_id[commit_index]
                commit_loc = get_commit_loc(commit)
                if not branch.hidden:
                    for link in git_diagram.get_child_links(commit, int(CommitLinkType.COMMIT)):
                        c = link.child

                        if c.branch.hidden:
                            continue

                        child_loc = get_commit_loc(c)
                        start = commit_loc.add(Point(DiagramRenderer.commit_radius, 0))
                        end = child_loc.minus(Point(DiagramRenderer.commit_radius, 0))

                        x_diff = abs(start.x - end.x)
                        curve_strength = x_diff * 0.8

                        s_control = start.add(Point(curve_strength, 0))
                        e_control = end.add(Point(-curve_strength, 0))
                        points = [start, s_control, e_control, end]

                        if link.prefix is not None:
                            points = [commit_loc, child_loc]

                        color = self.render_theme.line_color
                        is_same_branch = c.branch == branch

                        if is_same_branch and is_branch_color_overriden:
                            color = line_color
                        if link.color_str is not None:
                            parsed = DiagramRenderer.try_parse_color(link.color_str)
                            if parsed is not None:
                                color = parsed

                        self.draw_curve(draw, points, link.dash, color)

                    self.__draw_commit(draw, commit, commit_loc, color=branch_color, draw_mode=draw_mode, sha_length=sha_length)
        rgb_im = image.convert('RGB')

        final_width = int(rgb_im.width / DiagramRenderer.ANTIALIAS_SCALAR)
        final_height = int(rgb_im.height / DiagramRenderer.ANTIALIAS_SCALAR)
        rgb_im = rgb_im.resize((final_width, final_height), resample=Image.Resampling.LANCZOS)
        rgb_im.save(fp=outfile, format='JPEG', quality=100)

    def __commit_info_loc(self, commit_start_x: float, branch_y: float, commit_depth: int) -> Point:
        cx = commit_start_x + (commit_depth * (DiagramRenderer.commit_radius_w_pad + DiagramRenderer.commit_spacing_x))
        cy = int(branch_y + DiagramRenderer.commit_radius_w_pad)
        return Point(cx, cy)

    def __layout_diagram(self, git_diagram: GitDiagram, show_ids: bool, commit_start_x: float) -> Tuple[Dict[Branch, Tuple], Dict[Commit, Point], Tuple[float, float]]:
        branch_xys = dict()
        commit_xys: Dict[Commit, Point] = dict()

        x_extents = -1
        y_extents = -1

        bx = DiagramRenderer.x_pad
        by = DiagramRenderer.y_pad

        branches = git_diagram.branches()
        for i in range(len(branches)):
            branch = branches[i]

            bnw, bnh = self.__text_size(branch.name, DiagramRenderer.branch_font_size)
            bnxy = (DiagramRenderer.x_pad, int(by + bnh / 2.0))
            x_extents = max(x_extents, bnxy[0] + bnw)
            y_extents = max(y_extents, bnxy[1] + bnh)

            bw, bh = self.__calculate_branch_commits_size(branch, show_ids)
            branch_xys[branch] = bx, by, bw, bh
            commits = branch.commits()
            for c in commits:
                point = self.__commit_info_loc(commit_start_x, by, c.depth)
                commit_xys[c] = point
                x_extents = max(x_extents, point.x + DiagramRenderer.commit_radius_w_pad + + DiagramRenderer.x_pad)

            by += bh

            if i < len(branches) - 1:
                by += DiagramRenderer.commit_spacing_y

            y_extents = max(y_extents, by + DiagramRenderer.y_pad)

        return branch_xys, commit_xys, (x_extents, y_extents)

    def __calculate_max_commit_depth(self, git_diagram):
        max_depth = 0
        for branch in git_diagram.branches():
            for c in branch.commits():
                max_depth = max(max_depth, c.depth)
        return max_depth

    def __calculate_max_text_width(self, git_diagram):
        max_starting_cx = 0
        for branch in git_diagram.branches():
            (width, height) = self.__text_size(text=branch.name, font_size=DiagramRenderer.branch_font_size)
            max_starting_cx = max(max_starting_cx, DiagramRenderer.x_pad * 2 + width + DiagramRenderer.commit_radius)
        return max_starting_cx

    @staticmethod
    def try_parse_color(color_str) -> Optional[Color]:
        try:
            img_color = ImageColor.getrgb(color_str)
            return Color(img_color)
        except:
            return None
