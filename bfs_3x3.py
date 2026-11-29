from collections import deque
import time
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# ============================================================
# 八數碼 3×3 BFS 完整求解
# 目標盤面：1 2 3 / 4 5 6 / 7 8 _
# ============================================================

GOAL = (1, 2, 3, 4, 5, 6, 7, 8, 0)  # 0 代表空格

def get_neighbors(state):
    """回傳所有合法的下一個盤面"""
    neighbors = []
    idx = state.index(0)
    r, c = idx // 3, idx % 3
    for dr, dc in [(-1,0),(1,0),(0,-1),(0,1)]:
        nr, nc = r + dr, c + dc
        if 0 <= nr < 3 and 0 <= nc < 3:
            nidx = nr * 3 + nc
            lst = list(state)
            lst[idx], lst[nidx] = lst[nidx], lst[idx]
            neighbors.append(tuple(lst))
    return neighbors

def bfs_all():
    """
    從目標盤面反推（Retrograde BFS）
    dist[盤面] = 該盤面到達目標的最短步數
    """
    dist = {GOAL: 0}
    queue = deque([GOAL])
    
    while queue:
        state = queue.popleft()
        d = dist[state]
        for nb in get_neighbors(state):
            if nb not in dist:
                dist[nb] = d + 1
                queue.append(nb)
    
    return dist

# ---- 執行 ----
print("開始 BFS 反推所有三乘三盤面...")
t0 = time.time()
dist = bfs_all()
t1 = time.time()

total = len(dist)
elapsed = t1 - t0

print(f"\n【結果】")
print(f"可解盤面總數：{total:,} 個")
print(f"執行時間：{elapsed:.2f} 秒")

# ---- 步數分布 ----
from collections import Counter
step_count = Counter(dist.values())
max_step = max(step_count)

print(f"\n【步數分布】")
print(f"{'步數':>4}  {'盤面數':>8}  {'累計%':>7}")
cumsum = 0
for s in range(max_step + 1):
    cnt = step_count.get(s, 0)
    cumsum += cnt
    print(f"{s:>4}  {cnt:>8,}  {cumsum/total*100:>6.1f}%")

print(f"\n神之數字（最多步數）：{max_step} 步")
hardest = [state for state, d in dist.items() if d == max_step]
print(f"達到 {max_step} 步的盤面數：{len(hardest)} 個")
for s in hardest:
    rows = [list(s[i*3:i*3+3]) for i in range(3)]
    print(f"  {rows[0]}")
    print(f"  {rows[1]}")
    print(f"  {rows[2]}")
    print()

# ---- 畫長條圖 ----
steps = list(range(max_step + 1))
counts = [step_count.get(s, 0) for s in steps]

fig, ax = plt.subplots(figsize=(10, 5))
bars = ax.bar(steps, counts, color='steelblue', edgecolor='white', linewidth=0.5)

# 標記神之數字
ax.bar(max_step, step_count[max_step], color='crimson', edgecolor='white', label=f"神之數字 {max_step} 步")

ax.set_xlabel("最短步數", fontsize=12)
ax.set_ylabel("盤面數量", fontsize=12)
ax.set_title("三乘三八數碼：各步數盤面數量分布", fontsize=14)
ax.legend(fontsize=11)
ax.set_xticks(steps)

# 在最高的幾個bar上標數字
for i, (s, c) in enumerate(zip(steps, counts)):
    if c > 8000:
        ax.text(s, c + 300, f"{c:,}", ha='center', fontsize=7.5)

plt.tight_layout()
outpath = '/tmp/claude-0/-home-claude/ce6f8fd9-4b36-5e22-8a26-f0ce59c268ba/scratchpad/bfs_3x3_distribution.png'
plt.savefig(outpath, dpi=150)
print(f"\n長條圖已存至：{outpath}")
