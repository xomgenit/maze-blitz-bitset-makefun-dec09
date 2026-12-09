import os

# 64-Maze Blitz solver: reads /input/<id>.in, writes /output/<id>.out with
# the shortest S->E step count per maze, or -1 when unreachable.
# Translate tables, built once at import.
# TB: maze bytes -> binary digits for int(..., 2): walls and row breaks are
# '0', every open cell ('.', 'S', 'E') is '1'.
TB = bytes(48 if i in (35, 10) else 49 for i in range(256))
# TS: maze bytes -> scalar seen flags: walls and row breaks start seen.
TS = bytes(1 if i in (35, 10) else 0 for i in range(256))


def solve(data):
    answers = []
    nl = data.find(10)
    total = int(data[:nl])
    pos = nl + 1
    for _ in range(total):
        nl = data.find(10, pos)
        sp = data.find(32, pos)
        rows = int(data[pos:sp])
        cols = int(data[sp + 1:nl])
        width = cols + 1
        start = nl + 1
        length = rows * width - 1
        block = data[start:start + length]
        pos = start + length + 1
        answers.append(solve_maze(block, rows, cols, width))
    return answers


def scalar_bfs(block, width):
    # Flat BFS over the padded grid; the wall border rows plus the row-break
    # column mean neighbours are always in bounds and walls start seen.
    grid = b'#' * width + block + b'#' * width
    seen = bytearray(grid.translate(TS))
    start = grid.find(83)
    goal = grid.find(69)
    seen[start] = 1
    queue = [start]
    append = queue.append
    head = 0
    dist = 0
    while head < len(queue):
        end = len(queue)
        dist += 1
        while head < end:
            cell = queue[head]
            head += 1
            nxt = cell + 1
            if not seen[nxt]:
                if nxt == goal:
                    return dist
                seen[nxt] = 1
                append(nxt)
            nxt = cell - 1
            if not seen[nxt]:
                if nxt == goal:
                    return dist
                seen[nxt] = 1
                append(nxt)
            nxt = cell + width
            if not seen[nxt]:
                if nxt == goal:
                    return dist
                seen[nxt] = 1
                append(nxt)
            nxt = cell - width
            if not seen[nxt]:
                if nxt == goal:
                    return dist
                seen[nxt] = 1
                append(nxt)
    return -1


def solve_maze(block, rows, cols, width):
    # The whole maze becomes one big-int bitset in C: translate to binary
    # digits, then int(..., 2). Bit order is reversed, which is fine because
    # neighbour shifts are symmetric; the row-break bit pads each row so a
    # horizontal shift can never wrap into the next row.
    length = len(block)
    open_cells = int(block.translate(TB), 2)
    start_bit = 1 << (length - 1 - block.find(83))
    goal_bit = 1 << (length - 1 - block.find(69))
    avail_a = open_cells ^ start_bit
    avail_b = open_cells ^ goal_bit
    seen_a = start_bit
    seen_b = goal_bit
    front_a = start_bit
    front_b = goal_bit
    dist_a = 0
    dist_b = 0
    # Bidirectional bit-parallel BFS: one layer expansion is a handful of
    # big-int shifts/ors over the whole grid at once. Expanding both ends
    # also proves a walled-in pocket unreachable in a few layers.
    while front_a and front_b:
        front_a = ((front_a << 1) | (front_a >> 1)
                   | (front_a << width) | (front_a >> width)) & avail_a
        dist_a += 1
        if front_a & seen_b:
            return dist_a + dist_b
        avail_a ^= front_a
        seen_a |= front_a
        if not front_a:
            return -1
        front_b = ((front_b << 1) | (front_b >> 1)
                   | (front_b << width) | (front_b >> width)) & avail_b
        dist_b += 1
        if front_b & seen_a:
            return dist_a + dist_b
        avail_b ^= front_b
        seen_b |= front_b
        if dist_a == 32 and rows * cols >= 2500 \
                and front_a.bit_count() <= 12 and front_b.bit_count() <= 12:
            # Corridor maze: after 32 layers both frontiers are still tiny,
            # little of a mostly-walled grid is visited, so the path is long
            # and thin. Big-int layers would cost the full grid size each;
            # a flat scalar BFS walks the corridor far cheaper.
            open_count = open_cells.bit_count()
            if open_count <= 0.60 * rows * cols and \
                    seen_a.bit_count() + seen_b.bit_count() <= 0.15 * open_count:
                return scalar_bfs(block, width)
    return -1


def main():
    name = [n for n in os.listdir('/input') if n.endswith('.in')][0]
    with open('/input/' + name, 'rb') as handle:
        data = handle.read()
    out = '\n'.join(map(str, solve(data))) + '\n'
    with open('/output/' + name[:-3] + '.out', 'w') as handle:
        handle.write(out)


main()
