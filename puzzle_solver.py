"""
puzzle_solver.py — 互動式 N-Puzzle 解題程式
支援 3×3（8拼圖）與 4×4（15拼圖）
演算法：BFS、A*、BA*、IDA*
比較指標：展開節點數、執行時間
"""

import heapq
import time
import sys
from collections import deque

# ════════════════════════════════════════════
#  目標盤面
# ════════════════════════════════════════════
def goal_state(n):
    """n×n 拼圖的目標狀態（0 在最後）"""
    tiles = list(range(1, n * n)) + [0]
    return tuple(tiles)

# ════════════════════════════════════════════
#  啟發函數
# ════════════════════════════════════════════
def manhattan(state, n):
    dist = 0
    for i, tile in enumerate(state):
        if tile == 0:
            continue
        goal_r, goal_c = (tile - 1) // n, (tile - 1) % n
        cur_r,  cur_c  = i // n, i % n
        dist += abs(goal_r - cur_r) + abs(goal_c - cur_c)
    return dist

def linear_conflict(state, n):
    """曼哈頓距離 + 線性衝突（行+列）"""
    md = manhattan(state, n)
    lc = 0
    # 行衝突
    for r in range(n):
        row = [state[r * n + c] for c in range(n)]
        targets = [t for t in row if t != 0 and (t - 1) // n == r]
        for i in range(len(targets)):
            for j in range(i + 1, len(targets)):
                ti, tj = targets[i], targets[j]
                if row.index(ti) > row.index(tj):
                    lc += 2
    # 列衝突
    for c in range(n):
        col = [state[r * n + c] for r in range(n)]
        targets = [t for t in col if t != 0 and (t - 1) % n == c]
        for i in range(len(targets)):
            for j in range(i + 1, len(targets)):
                ti, tj = targets[i], targets[j]
                if col.index(ti) > col.index(tj):
                    lc += 2
    return md + lc

# ════════════════════════════════════════════
#  移動產生
# ════════════════════════════════════════════
def get_neighbors(state, n):
    """產生所有合法的下一盤面"""
    idx   = state.index(0)
    r, c  = idx // n, idx % n
    moves = []
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = r + dr, c + dc
        if 0 <= nr < n and 0 <= nc < n:
            new_state     = list(state)
            new_idx       = nr * n + nc
            new_state[idx], new_state[new_idx] = new_state[new_idx], new_state[idx]
            moves.append(tuple(new_state))
    return moves

# ════════════════════════════════════════════
#  可解性檢查
# ════════════════════════════════════════════
def is_solvable(state, n):
    flat = [x for x in state if x != 0]
    inv  = sum(flat[i] > flat[j] for i in range(len(flat)) for j in range(i+1, len(flat)))
    if n % 2 == 1:          # 奇數盤面：逆序數為偶數才可解
        return inv % 2 == 0
    else:                    # 偶數盤面：逆序數 + 空格所在行（從底部數）的奇偶性
        blank_row_from_bottom = n - state.index(0) // n
        return (inv + blank_row_from_bottom) % 2 == 1

# ════════════════════════════════════════════
#  BFS
# ════════════════════════════════════════════
def bfs(start, n, node_limit=500_000):
    goal   = goal_state(n)
    if start == goal:
        return 0, 0

    visited = {start}
    queue   = deque([(start, 0)])
    nodes   = 0

    while queue:
        state, depth = queue.popleft()
        nodes += 1
        if nodes >= node_limit:
            return nodes, None   # None = 未找到

        for nb in get_neighbors(state, n):
            if nb == goal:
                return nodes + 1, depth + 1
            if nb not in visited:
                visited.add(nb)
                queue.append((nb, depth + 1))

    return nodes, None

# ════════════════════════════════════════════
#  A*
# ════════════════════════════════════════════
def astar(start, n, h_func, node_limit=1_000_000):
    goal = goal_state(n)
    if start == goal:
        return 0, 0

    h0    = h_func(start, n)
    heap  = [(h0, 0, start)]
    g     = {start: 0}
    nodes = 0

    while heap:
        f, cost, state = heapq.heappop(heap)
        nodes += 1
        if nodes >= node_limit:
            return nodes, None

        if state == goal:
            return nodes, cost

        if cost > g.get(state, float('inf')):
            continue

        for nb in get_neighbors(state, n):
            new_cost = cost + 1
            if new_cost < g.get(nb, float('inf')):
                g[nb] = new_cost
                heapq.heappush(heap, (new_cost + h_func(nb, n), new_cost, nb))

    return nodes, None

# ════════════════════════════════════════════
#  IDA*
# ════════════════════════════════════════════
def idastar(start, n, h_func, time_limit=30.0):
    goal      = goal_state(n)
    if start == goal:
        return 0, 0

    threshold = h_func(start, n)
    nodes     = 0
    start_t   = time.time()

    def search(state, g, bound, prev):
        nonlocal nodes
        nodes += 1
        f = g + h_func(state, n)
        if f > bound:
            return f, False
        if state == goal:
            return g, True
        if time.time() - start_t > time_limit:
            return float('inf'), None   # None = timeout

        minimum = float('inf')
        for nb in get_neighbors(state, n):
            if nb == prev:
                continue
            result, found = search(nb, g + 1, bound, state)
            if found is True:
                return result, True
            if found is None:
                return float('inf'), None
            if result < minimum:
                minimum = result
        return minimum, False

    while True:
        result, found = search(start, 0, threshold, None)
        if found is True:
            return nodes, result
        if found is None:
            return nodes, None
        if result == float('inf'):
            return nodes, None
        threshold = result

# ════════════════════════════════════════════
#  BA* （雙向 A*，Meet-in-the-Middle）
# ════════════════════════════════════════════
def bastar(start, n, h_func, node_limit=1_000_000):
    goal = goal_state(n)
    if start == goal:
        return 0, 0

    # 正向：從 start 到 goal；反向：從 goal 到 start
    # open[0]=正向, open[1]=反向
    open_f = [(h_func(start, n), 0, start)]
    open_b = [(h_func(goal,  n), 0, goal )]
    g_f    = {start: 0}
    g_b    = {goal:  0}
    mu     = float('inf')   # 目前找到的最優解長度
    nodes  = 0

    while open_f and open_b:
        # 選展開方向：min f 較小的那邊
        f_top = open_f[0][0] if open_f else float('inf')
        b_top = open_b[0][0] if open_b else float('inf')

        if min(f_top, b_top) >= mu:
            break

        nodes += 1
        if nodes >= node_limit:
            return nodes, None

        if f_top <= b_top:
            # 展開正向
            f, cost, state = heapq.heappop(open_f)
            if cost > g_f.get(state, float('inf')):
                continue
            for nb in get_neighbors(state, n):
                new_cost = cost + 1
                if new_cost < g_f.get(nb, float('inf')):
                    g_f[nb] = new_cost
                    heapq.heappush(open_f, (new_cost + h_func(nb, n), new_cost, nb))
                    if nb in g_b:
                        mu = min(mu, new_cost + g_b[nb])
        else:
            # 展開反向
            f, cost, state = heapq.heappop(open_b)
            if cost > g_b.get(state, float('inf')):
                continue
            for nb in get_neighbors(state, n):
                new_cost = cost + 1
                if new_cost < g_b.get(nb, float('inf')):
                    g_b[nb] = new_cost
                    heapq.heappush(open_b, (new_cost + h_func(nb, n), new_cost, nb))
                    if nb in g_f:
                        mu = min(mu, new_cost + g_f[nb])

    if mu == float('inf'):
        return nodes, None
    return nodes, mu

# ════════════════════════════════════════════
#  繪圖
# ════════════════════════════════════════════
def plot_results(results, n):
    try:
        import warnings
        warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')
        import matplotlib
        matplotlib.rcParams['font.family'] = 'DejaVu Sans'
        import matplotlib.pyplot as plt
    except ImportError:
        print("\n⚠  matplotlib not found. Run: pip install matplotlib")
        return

    labels = [r['algo'] for r in results]
    nodes  = [r['nodes'] for r in results]
    times  = [r['time']  for r in results]
    colors = ['#2F5496', '#1F7A4E', '#C00000', '#7030A0']

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle(f'{n}x{n} Puzzle — Algorithm Comparison (Linear Conflict Heuristic)',
                 fontsize=13, fontweight='bold')

    # Left: nodes expanded
    ax = axes[0]
    bars = ax.bar(labels, nodes, color=colors, edgecolor='white', linewidth=1.2)
    ax.set_title('Nodes Expanded (fewer = better)', fontsize=12)
    ax.set_ylabel('Nodes')
    ax.set_yscale('symlog', linthresh=10)
    for bar, val in zip(bars, nodes):
        label = f'{val:,}' if val else 'N/A'
        ax.text(bar.get_x() + bar.get_width()/2, max(bar.get_height() * 1.05, 1),
                label, ha='center', va='bottom', fontsize=9, fontweight='bold')
    ax.grid(axis='y', alpha=0.3)
    ax.spines[['top','right']].set_visible(False)

    # Right: time
    ax = axes[1]
    bars = ax.bar(labels, times, color=colors, edgecolor='white', linewidth=1.2)
    ax.set_title('Execution Time (less = better)', fontsize=12)
    ax.set_ylabel('Time (seconds)')
    for bar, val in zip(bars, times):
        label = f'{val:.4f}s' if val else 'N/A'
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() * 1.05,
                label, ha='center', va='bottom', fontsize=9, fontweight='bold')
    ax.grid(axis='y', alpha=0.3)
    ax.spines[['top','right']].set_visible(False)

    plt.tight_layout()
    fname = f'puzzle_{n}x{n}_comparison.png'
    plt.savefig(fname, dpi=150, bbox_inches='tight')
    print(f"\n📊 圖表已儲存：{fname}")
    plt.show()

# ════════════════════════════════════════════
#  主程式
# ════════════════════════════════════════════
def main():
    print("=" * 55)
    print("  N-Puzzle 四演算法比較工具")
    print("  演算法：BFS、A*、BA*、IDA*")
    print("=" * 55)

    # 1. 輸入盤面大小
    while True:
        raw = input("\n請輸入盤面大小（3 → 3×3；4 → 4×4）：").strip()
        if raw in ('3', '4'):
            n = int(raw)
            break
        print("❌ 請輸入 3 或 4")

    total = n * n
    print(f"\n請輸入 {total} 個數字（以空白或換行分隔，空格用 0 表示）：")
    print(f"例如 {'1 2 3 4 5 6 7 8 0' if n==3 else '1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 0'}")

    # 2. 輸入盤面
    print("（輸入 r 可隨時重新輸入盤面）")
    nums = []
    while len(nums) < total:
        try:
            line = input(f"  → 已輸入 {len(nums)}/{total}，繼續輸入：").strip()
            if line.lower() == 'r':
                print("↩  重新輸入盤面")
                nums = []
                continue
            nums.extend(int(x) for x in line.split())
        except ValueError:
            print("❌ 請只輸入數字（或輸入 r 重新輸入）")
    nums = nums[:total]

    expected = set(range(total))
    if set(nums) != expected:
        print(f"❌ 數字必須包含 0～{total-1} 各一個，程式結束。")
        sys.exit(1)

    start = tuple(nums)
    goal  = goal_state(n)

    print(f"\n初始盤面：")
    for r in range(n):
        row = [str(start[r*n+c]).rjust(3) for c in range(n)]
        print("  " + " ".join(row))
    print(f"\n目標盤面：")
    for r in range(n):
        row = [str(goal[r*n+c]).rjust(3) for c in range(n)]
        print("  " + " ".join(row))

    if not is_solvable(start, n):
        print("\n❌ 此盤面無解（逆序數奇偶性不符），程式結束。")
        sys.exit(1)

    if start == goal:
        print("\n✅ 盤面已是目標狀態，不需移動。")
        sys.exit(0)

    h_func = linear_conflict
    results = []

    BFS_LIMIT  = 500_000     if n == 3 else  2_000_000
    AS_LIMIT   = 1_000_000   if n == 3 else 10_000_000
    ida_limit  = 30.0        if n == 3 else 300.0

    if n == 4:
        print("\n⏳ 4×4 盤面較複雜，各演算法可能需要數秒至數分鐘，請耐心等候...")
        print(f"   BFS 上限 {BFS_LIMIT//10000:.0f} 萬節點；A*/BA* 上限 {AS_LIMIT//10000:.0f} 萬節點；IDA* 上限 {int(ida_limit)} 秒")

    def step_label(steps, nodes, limit):
        if steps is not None:
            return f"{steps} 步"
        else:
            return f">{limit:,} 節點未完成"

    print("\n" + "─" * 62)
    print(f"{'演算法':<10} {'展開節點數':>14} {'步數':>18} {'時間(秒)':>10}")
    print("─" * 62)

    # BFS
    t0 = time.perf_counter()
    bfs_nodes, bfs_steps = bfs(start, n, node_limit=BFS_LIMIT)
    bfs_time = time.perf_counter() - t0
    print(f"{'BFS':<10} {bfs_nodes:>14,} {step_label(bfs_steps, bfs_nodes, BFS_LIMIT):>18} {bfs_time:>10.4f}")
    results.append({'algo':'BFS', 'nodes':bfs_nodes, 'steps':bfs_steps, 'time':bfs_time})

    # A*
    t0 = time.perf_counter()
    as_nodes, as_steps = astar(start, n, h_func, node_limit=AS_LIMIT)
    as_time = time.perf_counter() - t0
    print(f"{'A*':<10} {as_nodes:>14,} {step_label(as_steps, as_nodes, AS_LIMIT):>18} {as_time:>10.4f}")
    results.append({'algo':'A*', 'nodes':as_nodes, 'steps':as_steps, 'time':as_time})

    # BA*
    t0 = time.perf_counter()
    ba_nodes, ba_steps = bastar(start, n, h_func, node_limit=AS_LIMIT)
    ba_time = time.perf_counter() - t0
    print(f"{'BA*':<10} {ba_nodes:>14,} {step_label(ba_steps, ba_nodes, AS_LIMIT):>18} {ba_time:>10.4f}")
    results.append({'algo':'BA*', 'nodes':ba_nodes, 'steps':ba_steps, 'time':ba_time})

    # IDA*
    t0 = time.perf_counter()
    ida_nodes, ida_steps = idastar(start, n, h_func, time_limit=ida_limit)
    ida_time = time.perf_counter() - t0
    ida_slabel = f"{ida_steps} 步" if ida_steps is not None else f"逾時(>{int(ida_limit)}秒)"
    print(f"{'IDA*':<10} {ida_nodes:>14,} {ida_slabel:>18} {ida_time:>10.4f}")
    results.append({'algo':'IDA*', 'nodes':ida_nodes, 'steps':ida_steps, 'time':ida_time})

    print("─" * 62)
    print(f"※ BFS 節點上限 {BFS_LIMIT:,}；A*/BA* 上限 {AS_LIMIT:,}；IDA* 逾時 {int(ida_limit)} 秒")
    print("※ 啟發函數：線性衝突（曼哈頓距離 + 行列衝突懲罰）")
    print("※ 有上限的結果代表「已展開該數量節點但尚未找到解」")

    # 畫圖
    for r in results:
        if r['nodes'] is None:
            r['nodes'] = 0
        if r['time'] is None:
            r['time'] = 0.0

    plot_results(results, n)

if __name__ == '__main__':
    while True:
        main()
        again = input("\n🔄 要再測試一個盤面嗎？（y/n）：").strip().lower()
        if again != 'y':
            print("程式結束。")
            break
        print("\n" + "=" * 55)
