from enum import IntFlag


class DrawMode(IntFlag):
    NONE = 0
    INTEGER_IDS = 1 << 0
    SHAS = 1 << 1
    GLOBAL_IDS = 1 << 2
