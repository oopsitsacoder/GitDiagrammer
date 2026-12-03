import random
import re
import uuid
from io import TextIOWrapper

from DataStructures import GitDiagram, CommitLink, CommitLinkType


class InputParser:

    def __init__(self):

        branch_name_reg = r'[A-z0-9\-_\/]+'
        connection_reg = r'(?P<cherry_pick>\*)?(?P<dash>[-\.]{1,2})>'

        self.random = random.Random()
        self.random.seed(0)

        # Not a line regex!
        self.branch_index_regex = re.compile(rf'(?P<branch_name>{branch_name_reg})\.(?P<commit_index>[0-9]+)')

        # Line regexes
        self.branch_line_regex = re.compile(rf'^(?P<hidden>h?)branch:\s*(?P<branch_name>{branch_name_reg})(\s+as\s+(?P<short_branch_name>{branch_name_reg}))?\s*(\(color=(?P<color>.+)\))?$')
        self.branch_commits_line_regex = re.compile(rf'^(?P<branch_name>{branch_name_reg})\s*:\s*(?P<leading_line>-*)(?P<commit_indices>[0-9,\s]+)(?P<trailing_line>-*)$')
        merge_line_regex_str = rf'^(?P<branch_name1>{branch_name_reg})\.(?P<commit_index1>[0-9]+)\s*{connection_reg}\s*(?P<branch_name2>{branch_name_reg})\.(?P<commit_index2>[0-9]+)\s*(\(color=(?P<color>.+)\))?$'
        self.merge_line_regex = re.compile(merge_line_regex_str)
        self.after_line_regex = re.compile(rf'^(?P<branch_name1>{branch_name_reg})\.(?P<commit_index1>[0-9]+)\s*after\s*(?P<branch_name2>{branch_name_reg})\.(?P<commit_index2>[0-9]+)$')
        self.break_after_line_regex = re.compile(rf'$break\s*after\s*(?P<branch_name>{branch_name_reg})\.(?P<commit_index>[0-9]+)^')
        self.label_line_regex = re.compile(rf'^label\[(?P<x>{0-9}+),\s*(?P<y>{0-9}+)\]:\s*(?P<label>.+)$')

    def parse(self, input_text: str):
        lines = input_text.split('\n')
        return self.parse_from_lines(lines)

    def parse_from_file(self, filename: str):
        with open(filename, 'r', encoding='utf-8') as infile:
            return self.parse_from_lines(infile.readlines())

    def parse_from_io(self, io: TextIOWrapper):
        return self.parse_from_lines(io.readlines())

    def parse_from_lines(self, input_lines: list[str]):
        git_diagram = GitDiagram()

        for line in input_lines:
            try:
                line = line.strip()
                if line == '':
                    continue

                if line.startswith('#'):
                    continue

                ways_to_parse = {
                    'Branch Line': lambda inp: self.parse_branch_line(inp[0], inp[1]),
                    'Merge Line': lambda inp: self.parse_connection_line(inp[0], inp[1]),
                    'Multi-Commit Line': lambda inp: self.parse_multi_commit_line(inp[0], inp[1]),
                    'After Line': lambda inp: self.parse_after_line(inp[0], inp[1]),
                    'Break Line': lambda inp: self.parse_break_after_line(inp[0], inp[1]),
                    'Label Line': lambda inp: self.parse_label_line(inp[0], inp[1])
                }

                input_data = (line, git_diagram)
                success = False
                for wtp in ways_to_parse:
                    func = ways_to_parse[wtp]
                    (s, _) = func(input_data)
                    success |= s
                    if success:
                        break
                if not success:
                    print(f'Error parsing line \"{line}\"')
            except Exception as e:
                print(f'Error parsing line \"{line}\"\n{e}')

        git_diagram.finalize()
        return git_diagram

    def parse_multi_commit_line(self, input_str, git_diagram):
        match = self.branch_commits_line_regex.match(input_str)
        is_match = match is not None
        branch = None
        if is_match:
            print(f'Multi-commit line match {input_str}')
            leading_line = match.group('leading_line')
            trailing_line = match.group('trailing_line')
            indices_str = match.group('commit_indices')
            indices_split = indices_str.split(',')

            indices = []
            for split_index_str in indices_split:
                stripped = split_index_str.strip()
                if stripped != '':
                    parsed = int(stripped)
                    indices.append(parsed)

            if len(indices) > 0:
                branch = git_diagram.get_or_create_branch(match.group('branch_name'))
                for ind in indices:
                    branch.get_or_create_commit_by_index(ind)

            if leading_line == '-':
                branch.leading_line = True
            if trailing_line == '-':
                branch.trailing_line = True

            return True, (branch,)
        return False, (branch,)

    def parse_connection_line(self, input_str, git_diagram):
        match = self.merge_line_regex.match(input_str)
        is_match = match is not None
        branch1 = None
        branch2 = None
        commit1 = None
        commit2 = None
        prefix = None
        if is_match:
            branch1 = git_diagram.get_or_create_branch(match.group('branch_name1'))
            index1 = int(match.group('commit_index1'))
            commit1 = branch1.get_or_create_commit_by_index(index1)

            branch2 = git_diagram.get_or_create_branch(match.group('branch_name2'))
            index2 = int(match.group('commit_index2'))
            commit2 = branch2.get_or_create_commit_by_index(index2)

            dash = match.group('dash')

            color_str = None
            try:
                color_str = match.group('color')
            except:
                pass

            prefix = match.group('cherry_pick')

            link = CommitLink(commit1, commit2, dash=dash, color_str=color_str, prefix=prefix)
            git_diagram.add_link(link)

        return is_match, ((branch1, commit1), (branch2, commit2))

    def parse_branch_line(self, input_str, git_diagram):
        match = self.branch_line_regex.match(input_str)
        is_match = match is not None
        branch = None
        if is_match:
            branch_name = match.group('branch_name')
            short_branch_name = match.group('short_branch_name')
            branch = git_diagram.get_or_create_branch(branch_name, short_branch_name)
            branch.short_branch_name = short_branch_name
            hidden_match = match.group('hidden')
            color_match = match.group('color')

            print(f'Parsed branch line: {branch_name}/{short_branch_name} {color_match}')

            branch.color_str = color_match
            branch.hidden = hidden_match == 'h'

        return is_match, (branch,)

    def parse_after_line(self, input_str, git_diagram):
        match = self.after_line_regex.match(input_str)
        is_match = match is not None
        branch1 = None
        branch2 = None
        commit1 = None
        commit2 = None
        if is_match:
            branch1 = git_diagram.get_or_create_branch(match.group('branch_name1'))
            index1 = int(match.group('commit_index1'))
            commit1 = branch1.get_or_create_commit_by_index(index1)

            branch2 = git_diagram.get_or_create_branch(match.group('branch_name2'))
            index2 = int(match.group('commit_index2'))
            commit2 = branch2.get_or_create_commit_by_index(index2)

            spacing_link = CommitLink(commit2, commit1, CommitLinkType.SPACING)
            git_diagram.add_link(spacing_link)

        return is_match, ((branch1, commit1), (branch2, commit2))

    def parse_break_after_line(self, input_str, git_diagram):
        match = self.break_after_line_regex.match(input_str)
        is_match = match is not None
        if is_match:
            branch = git_diagram.get_or_create_branch(match.group('branch_name'))
            index = int(match.group('commit_index'))
            commit1 = branch.get_or_create_commit_by_index(index)
            commit2 = branch.get_or_create_commit_by_index(index + 1)
            spacing_link = CommitLink(commit1, commit2, CommitLinkType.BREAK)
            if not git_diagram.add_link(spacing_link):
                print("Could not add spacing link!")

        return is_match, None

    def parse_by_branch_index(self, input_str, git_diagram):
        # branch.1
        match = self.branch_index_regex.match(input_str)
        is_match = match is not None

        branch = None
        commit = None

        if is_match:
            branch = git_diagram.get_or_create_branch(match.group('branch_name'))
            index = int(match.group('commit_index'))
            commit = branch.get_or_create_commit_by_index(index)

        return is_match, (branch, commit)
