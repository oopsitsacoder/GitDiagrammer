import random
import uuid
from enum import IntFlag
from typing import Optional


class CommitLinkType(IntFlag):
    COMMIT = 1
    SPACING = 1 << 1
    BREAK = 1 << 2

    DEFAULT = COMMIT | BREAK


class GitDiagram:
    def __init__(self):
        self.title = 'GitDiagram'
        self.__branch_name_lookup = dict()
        self.__branch_set = set()

        self.links = []

        self.__branch_add_order = dict()
        self.__branches_list = None

    def add_link_from_commits(self, commit1, commit2, dash='-'):
        cl = CommitLink(commit1, commit2, dash=dash)
        return self.add_link(cl)

    def add_link(self, link):
        for alink in self.links:
            if alink.parent == link.parent and alink.child == link.child:
                return False
        self.links.append(link)
        return True

    def get_or_create_branch(self, branch_name: str, short_branch_name: Optional[str] = None):
        if branch_name not in self.__branch_name_lookup:
            num_existing_branches = len(self.__branch_set)
            branch = Branch(branch_name, self, short_branch_name)
            self.__branch_set.add(branch)
            self.__branch_add_order[branch_name] = num_existing_branches + 1
            self.__branches_list = None

            self.__branch_name_lookup[branch_name] = branch
            if short_branch_name is not None:
                self.__branch_name_lookup[short_branch_name] = branch

        branch = self.__branch_name_lookup[branch_name]
        return branch

    def branches(self):
        if self.__branches_list is None:
            self.__branches_list = []
            keys = list(map(lambda b: b.name, self.__branch_set))
            keys.sort(key=lambda k: self.__branch_add_order[k])
            for k in keys:
                self.__branches_list.append(self.__branch_name_lookup[k])
            self.finalize()

        return self.__branches_list

    def finalize(self):
        roots = self.__finalize_branches()
        for r in roots:
            self.__set_commit_depths(r)

    def __finalize_branches(self):
        root_commits = set()
        for branch in self.branches():
            branch.finalize()
            for c in branch.commits():
                if len(self.get_parents(c)) == 0:
                    root_commits.add(c)
        return root_commits

    def __set_commit_depths(self, c, depth=0, visited=None):
        if visited is None:
            visited = set()

        # if c in visited:
        #     return

        visited.add(c)

        orig_depth = c.depth
        new_depth = max(depth, orig_depth)
        c.depth = new_depth

        m = int(CommitLinkType.DEFAULT | CommitLinkType.SPACING)

        for c in self.get_children(c, m):
            self.__set_commit_depths(c, depth + 1, visited)

    def get_child_links(self, commit, commit_link_type=int(CommitLinkType.DEFAULT)):
        children = []
        for link in self.links:
            if link.parent == commit:
                if not link.matches(commit_link_type):
                    continue

                if link.child not in children:
                    children.append(link)
        return children

    def get_children(self, commit, commit_link_type=int(CommitLinkType.DEFAULT)):
        return map(lambda l: l.child, self.get_child_links(commit, commit_link_type))

    def get_parents(self, commit, commit_link_type=int(CommitLinkType.DEFAULT)):
        parents = []
        for link in self.links:
            if link.child == commit:
                if not link.matches(commit_link_type):
                    continue

                if link.parent not in parents:
                    parents.append(link.parent)
        return parents

class Branch:
    def __init__(self, name, diagram: GitDiagram, short_branch_name:Optional[str]):
        self.name = name
        self.short_branch_name = short_branch_name
        self.diagram = diagram
        self.commits_by_int_id = dict()
        self.leading_line = False
        self.trailing_line = False
        self.color_str = None
        self.hidden = False

    def get_or_create_commit_by_index(self, int_id: int):
        if int_id not in self.commits_by_int_id:
            self.commits_by_int_id[int_id] = Commit(int_id, self)
        return self.commits_by_int_id[int_id]

    def commits(self):
        return self.commits_by_int_id.values()

    def finalize(self):

        indices = list(self.commits_by_int_id.keys())
        indices.sort()

        for i in range(len(indices)):
            index = indices[i]
            commit = self.commits_by_int_id[index]
            commit.drawing_index = i
            if i < len(indices) - 1:
                next_index = indices[i + 1]
                next_commit = self.commits_by_int_id[next_index]
                self.diagram.add_link_from_commits(commit, next_commit)

    def __str__(self):
        return f'Branch-{self.name}'

    def __repr__(self):
        return self.__str__()


class Commit:
    def __init__(self, integer_id: int, branch: Branch):
        r = random.Random()
        r.seed(f'{branch.name}_{integer_id}')
        self.sha = uuid.UUID(int=r.getrandbits(128))
        self.integer_id = integer_id
        self.branch = branch
        self.drawing_index = 0
        self.depth = 0
        self.global_id:int = 0

    def str_with_children(self):
        return f'{self.__str__()} -> [{",".join(map(lambda c: str(c), self.branch.diagram.get_children(self)))}]'

    def __str__(self):
        return f'Commit-[{self.integer_id}]{str(self.sha)[:6]}'

    def __repr__(self):
        return self.__str__()


class CommitLink:
    def __init__(self, parent, child, link_type=CommitLinkType.COMMIT, dash='-', color_str=None, prefix=None):
        self.parent = parent
        self.child = child
        self.link_type = link_type
        self.dash = dash
        self.color_str = color_str
        self.prefix=prefix

    def matches(self, link_type:int):
        match = (int(self.link_type) & link_type) != 0
        return match
