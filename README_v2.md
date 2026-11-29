# 8/15-Puzzle Solver（C++ + Python）

以 BFS、A\*、BA\*、IDA\* 四種演算法求解 N-Puzzle，比較節點數與執行時間。

---

## 檔案結構

```
8-puzzle/
├── puzzle_core.cpp   ← C++ 核心演算法
├── Makefile          ← 一行編譯
├── puzzle_solver.py  ← Python 主程式（輸入 / 輸出 / 畫圖）
├── bfs_3x3.py        ← （舊版）
└── README.md
```

---

## 使用方式（GitHub Codespaces）

### 第一步：編譯 C++ 核心

開啟 Codespaces Terminal，執行：

```bash
make
```

> 只需執行一次。之後 `puzzle_solver.py` 會自動偵測是否已編譯。

### 第二步：執行主程式

```bash
python puzzle_solver.py
```

### 操作流程

1. 輸入盤面大小（`3` 或 `4`）
2. 依序輸入盤面數字，以空白或換行分隔（`0` 代表空格）
3. 隨時輸入 `r` 可重新輸入
4. 程式自動執行四種演算法，顯示結果表格並儲存 `puzzle_result.png`
5. 結束後詢問是否繼續測試其他盤面

### 範例輸入（3×3，解法 20 步）

```
請輸入盤面大小（3 或 4）：3
1 2 3 4 0 8 7 6 5
```

---

## 演算法說明

| 演算法 | 說明 | 記憶體 |
|--------|------|--------|
| BFS | 廣度優先，保證最優 | 高 |
| A\* | 啟發式搜尋（Manhattan + Linear Conflict） | 中 |
| BA\* | 雙向 A\*，從起點與終點同時搜尋 | 中 |
| IDA\* | 迭代加深 A\*，記憶體極低 | 極低 |

---

## 限制說明

- **3×3**：所有演算法均可在數秒內完成。
- **4×4**：BFS / A\* / BA\* 設有節點上限；IDA\* 設有 5 分鐘時間上限。  
  最優步數 ≥ 50 的困難盤面可能無法在限時內完成（即使用 C++ 也需數小時）。

---

## 需求

- Python 3.8+
- matplotlib（`pip install matplotlib`）
- g++（GitHub Codespaces 內建）
