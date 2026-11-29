import subprocess, json, os, sys, time, warnings

warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')
import matplotlib
matplotlib.rcParams['font.family'] = 'DejaVu Sans'
import matplotlib.pyplot as plt

# ── 自動編譯 ──────────────────────────────────────────────────────────────────

def ensure_compiled():
    exe = os.path.join(os.path.dirname(__file__), 'puzzle_core')
    cpp = os.path.join(os.path.dirname(__file__), 'puzzle_core.cpp')
    if not os.path.exists(exe):
        print("🔨 Compiling puzzle_core.cpp ...")
        r = subprocess.run(['g++', '-O2', '-std=c++17', '-o', exe, cpp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print("❌ Compile failed:\n", r.stderr)
            sys.exit(1)
        print("✅ Compiled successfully.\n")
    return exe

# ── 輸入 ──────────────────────────────────────────────────────────────────────

def read_board(n):
    total = n * n
    tiles = []
    print(f"\n請輸入 {n}×{n} 的盤面數字（空格為 0），以空白或換行分隔。")
    print("（隨時輸入 r 重新開始輸入）")
    while len(tiles) < total:
        remaining = total - len(tiles)
        try:
            line = input(f"  已輸入 {len(tiles)}/{total}，還需 {remaining} 個數字：").strip()
        except EOFError:
            break
        if line.lower() == 'r':
            print("🔄 重新開始輸入\n")
            tiles = []
            continue
        for tok in line.split():
            if tok.lower() == 'r':
                print("🔄 重新開始輸入\n")
                tiles = []
                break
            try:
                v = int(tok)
                if v < 0 or v >= total:
                    print(f"  ⚠️  數字必須在 0–{total-1}，請重輸")
                    break
                if v in tiles:
                    print(f"  ⚠️  {v} 已出現過，請重輸")
                    break
                tiles.append(v)
            except ValueError:
                print(f"  ⚠️  '{tok}' 不是整數")
                break
    return tuple(tiles)

def is_solvable(state, n):
    flat = [x for x in state if x != 0]
    inv = sum(flat[i] > flat[j]
              for i in range(len(flat)) for j in range(i+1, len(flat)))
    if n % 2 == 1:
        return inv % 2 == 0
    else:
        blank_row_from_bottom = n - list(state).index(0) // n
        return (inv + blank_row_from_bottom) % 2 == 1

# ── 執行 C++ ──────────────────────────────────────────────────────────────────

def run_cpp(exe, n, state):
    args = [exe, str(n)] + [str(x) for x in state]
    r = subprocess.run(args, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print("❌ puzzle_core error:", r.stderr)
        return None
    return json.loads(r.stdout.strip())

# ── 顯示與畫圖 ────────────────────────────────────────────────────────────────

ALGO_LABELS = ['BFS', 'A*', 'BA*', 'IDA*']
ALGO_KEYS   = ['bfs', 'astar', 'bastar', 'idastar']

def print_board(state, n):
    print()
    for r in range(n):
        print("  " + " ".join(str(state[r*n+c]).rjust(3) for c in range(n)))
    print()

def step_label(found, steps, nodes):
    if found:
        return f"{steps} steps"
    return f">{nodes:,} nodes\n(not done)"

def show_results(data, n):
    print("\n" + "="*55)
    print(f"{'Algorithm':<10} {'Nodes':>12} {'Steps':>8} {'Time (s)':>10}")
    print("-"*55)
    for key, label in zip(ALGO_KEYS, ALGO_LABELS):
        d = data[key]
        steps = str(d['steps']) if d['found'] else 'N/A'
        nodes = f"{d['nodes']:,}"
        print(f"{label:<10} {nodes:>12} {steps:>8} {d['elapsed']:>10.3f}")
    print("="*55)

def plot_results(data, n):
    nodes  = [data[k]['nodes']   for k in ALGO_KEYS]
    times  = [data[k]['elapsed'] for k in ALGO_KEYS]
    labels = [step_label(data[k]['found'], data[k]['steps'], data[k]['nodes'])
              for k in ALGO_KEYS]

    colors = ['#4C72B0','#DD8452','#55A868','#C44E52']

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle(f"{n}x{n} Puzzle — Algorithm Comparison", fontsize=14, fontweight='bold')

    # Nodes expanded
    bars1 = ax1.bar(ALGO_LABELS, nodes, color=colors)
    ax1.set_title("Nodes Expanded")
    ax1.set_ylabel("Nodes")
    ax1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda x, _: f'{int(x):,}'))
    for bar, lbl in zip(bars1, labels):
        ax1.text(bar.get_x()+bar.get_width()/2, bar.get_height()*1.01,
                 lbl, ha='center', va='bottom', fontsize=8)

    # Time
    bars2 = ax2.bar(ALGO_LABELS, times, color=colors)
    ax2.set_title("Execution Time (s)")
    ax2.set_ylabel("Seconds")
    for bar, lbl in zip(bars2, labels):
        ax2.text(bar.get_x()+bar.get_width()/2, bar.get_height()*1.01,
                 lbl, ha='center', va='bottom', fontsize=8)

    plt.tight_layout()
    plt.savefig('puzzle_result.png', dpi=120)
    print("\n📊 Chart saved to puzzle_result.png")
    try:
        plt.show()
    except Exception:
        pass

# ── main ──────────────────────────────────────────────────────────────────────

def main():
    exe = ensure_compiled()

    while True:
        # 選擇盤面大小
        while True:
            try:
                raw = input("請輸入盤面大小（3 或 4）：").strip()
            except EOFError:
                return
            if raw in ('3','4'):
                n = int(raw)
                break
            print("⚠️  請輸入 3 或 4")

        # 輸入盤面
        state = read_board(n)

        # 顯示盤面
        print("\n📋 你輸入的盤面：")
        print_board(state, n)

        # 目標盤面
        goal = tuple(list(range(1, n*n)) + [0])
        print("🎯 目標盤面：")
        print_board(goal, n)

        # 檢查是否可解
        if not is_solvable(state, n):
            print("⚠️  此盤面無解（奇偶性檢查失敗）。請重新輸入。\n")
            continue

        if state == goal:
            print("✅ 盤面已是目標狀態，不需要求解。\n")
        else:
            if n == 4:
                print("ℹ️  4×4 盤面：BFS/A*/BA* 有節點上限，IDA* 有時間上限（5 分鐘）。")
                print("   困難盤面（最優步數 ≥ 50）IDA* 可能也無法在限時內完成。\n")

            print("🚀 開始計算，請稍候...\n")
            data = run_cpp(exe, n, state)
            if data is None:
                continue

            show_results(data, n)
            plot_results(data, n)

        # 繼續？
        try:
            again = input("\n🔄 要再測試一個盤面嗎？（y/n）：").strip().lower()
        except EOFError:
            break
        if again != 'y':
            print("👋 再見！")
            break

if __name__ == '__main__':
    main()
