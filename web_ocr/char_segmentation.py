"""
char_segmentation.py — 字符左右边界分割模块（三种独立算法对比）

每种算法输入相同、输出格式一致，便于 A/B/C 测试对比。

输入:
    line_gray: 单行灰度图 (h, w), uint8
    seeds:     CTC 字符中心 [(cx, ch), ...]  行内水平坐标
    line_h:    行高
    line_w:    行宽

输出:
    [(left, right), ...]  每个字符在行内的水平范围

══════════════════════════════════════════════════════════════
方案 A: 二值连通域 + 双向射线外扩（从种子向左右搜前景边界）
方案 B: 投影谷底 + 宽度正则化迭代收敛（推荐）
方案 C: 动态规划全局最优分割（理论上界）
══════════════════════════════════════════════════════════════
"""

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d


# ═══════════════════════════════════════════════════════════════
# 共享预处理
# ═══════════════════════════════════════════════════════════════

def _compute_signals(line_gray, line_h, line_w):
    """顶部/底部/边缘投影 → 归一化后的信号数组"""
    gray_inv = 255.0 - line_gray.astype(np.float64)
    top_g = gray_inv[:max(1, line_h // 3), :].mean(axis=0)
    bot_g = gray_inv[2 * line_h // 3:, :].mean(axis=0)
    edge_g = np.abs(cv2.Sobel(line_gray, cv2.CV_64F, 1, 0, ksize=3)).mean(axis=0)

    for arr in [top_g, bot_g, edge_g]:
        arr[:] = gaussian_filter1d(arr, sigma=max(0.8, line_w / 200))
        if arr.max() > arr.min():
            arr[:] = (arr - arr.min()) / (arr.max() - arr.min())

    gap_signal = (1.0 - top_g) * 0.4 + (1.0 - bot_g) * 0.4 + (1.0 - edge_g) * 0.2
    col_fg = (top_g + bot_g) / 2.0
    return top_g, bot_g, edge_g, col_fg, gap_signal


def _make_binary(line_gray, line_w):
    """双阈值二值化（OTSU + 自适应高斯取并集）"""
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    line_eq = clahe.apply(line_gray)
    _, bin1 = cv2.threshold(line_eq, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    win_sz = max(3, min(99, (line_w // 4) | 1))
    bin2 = cv2.adaptiveThreshold(line_gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                  cv2.THRESH_BINARY_INV, win_sz, 4)
    return cv2.bitwise_or(bin1, bin2)


def _morph_close(binary, line_h, char_spacing):
    """自适应核闭运算"""
    kw = max(2, int(char_spacing / 12))
    kh = max(2, line_h // 10)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kw, kh))
    return cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)


# ═══════════════════════════════════════════════════════════════
# 初始投影谷底边界（三种方案共用）
# ═══════════════════════════════════════════════════════════════

def _init_boundaries(seeds, col_fg, edge_g, gap_signal, line_w):
    """
    投影谷底搜索 → 初始字符边界。
    返回: [b0=0, b1, b2, ..., bN=line_w]
    """
    n = len(seeds)

    # CTC 间隙初始位置
    init_bounds = [0]
    for i in range(n - 1):
        lo = seeds[i][0] + max(2, (seeds[i + 1][0] - seeds[i][0]) // 4)
        hi = seeds[i + 1][0] - max(2, (seeds[i + 1][0] - seeds[i][0]) // 4)
        if lo < hi:
            gap_x = lo + int(np.argmax(gap_signal[lo:hi]))
        else:
            gap_x = (seeds[i][0] + seeds[i + 1][0]) // 2
        init_bounds.append(gap_x)
    init_bounds.append(line_w)

    # 宽松前景起止
    fg_thresh = 0.08
    fg_ends = []
    for i in range(n):
        r_left, r_right = init_bounds[i], init_bounds[i + 1]
        fg_l = r_left
        for x in range(r_left, r_right):
            if col_fg[x] > fg_thresh:
                fg_l = x
                break
        fg_r = r_right - 1
        for x in range(r_right - 1, r_left - 1, -1):
            if col_fg[x] > fg_thresh:
                fg_r = x + 1
                break
        fg_ends.append((fg_l, fg_r))

    # 谷底精确边界
    boundaries = [0]
    for i in range(n - 1):
        gap_start = max(0, fg_ends[i][1])
        gap_end = min(line_w, fg_ends[i + 1][0])

        if gap_end > gap_start + 3:
            region_fg = col_fg[gap_start:gap_end].copy()
            region_edge = edge_g[gap_start:gap_end].copy()
            if region_fg.max() > region_fg.min():
                region_fg = (region_fg - region_fg.min()) / (region_fg.max() - region_fg.min())
            if region_edge.max() > region_edge.min():
                region_edge = (region_edge - region_edge.min()) / (region_edge.max() - region_edge.min())
            combined = region_fg * 0.5 + region_edge * 0.5
            valley = gap_start + int(np.argmin(combined))
        else:
            valley = (gap_start + gap_end) // 2

        boundaries.append(valley)
    boundaries.append(line_w)

    return boundaries


# ═══════════════════════════════════════════════════════════════
# 方案 A：连通域射线搜索
# ═══════════════════════════════════════════════════════════════

def method_a_cc_ray(line_gray, seeds, line_h, line_w):
    """
    方案 A：二值连通域 + 双向射线外扩。

    核心思路：
    1. 从 CTC 种子点向左右做射线搜索，遇到连续空白列即边界
    2. 用二值图连通域做精确边界验证
    3. 边界受相邻投影谷底约束，防止字符重叠

    特点：局部贪心，每字符独立决策，射线保证不切笔画。
    """
    n = len(seeds)
    if n < 2:
        return [(0, line_w) for _ in seeds]

    _, _, edge_g, col_fg, gap_signal = _compute_signals(line_gray, line_h, line_w)
    boundaries_init = _init_boundaries(seeds, col_fg, edge_g, gap_signal, line_w)

    char_spacing = line_w / max(1, n)
    binary = _make_binary(line_gray, line_w)
    binary_closed = _morph_close(binary, line_h, char_spacing)

    results = []
    for i, (cx, ch) in enumerate(seeds):
        left_bound = max(0, boundaries_init[i])
        right_bound = min(line_w, boundaries_init[i + 1])
        gap_thresh = max(2, int(char_spacing / 6))  # 连续空白阈值

        # ── 向左搜索 ──
        search_left = cx
        blank_run = 0
        max_search = max(5, int(char_spacing * 0.6))
        for x in range(cx, max(0, cx - max_search) - 1, -1):
            if not binary_closed[:, x].any():
                blank_run += 1
                if blank_run >= gap_thresh:
                    search_left = x + blank_run
                    break
            else:
                blank_run = 0
        else:
            search_left = max(0, cx - max_search)

        # ── 向右搜索 ──
        search_right = cx
        blank_run = 0
        for x in range(cx, min(line_w, cx + max_search)):
            if not binary_closed[:, x].any():
                blank_run += 1
                if blank_run >= gap_thresh:
                    search_right = x - blank_run + 1
                    break
            else:
                blank_run = 0
        else:
            search_right = min(line_w, cx + max_search)

        # ── 连通域精确定界（在射线搜索范围内） ──
        region = binary_closed[:, search_left:search_right]
        if region.size > 0:
            col_has_fg = (region > 0).any(axis=0)
            fg_cols = np.where(col_has_fg)[0]
            if len(fg_cols) > 0:
                final_left = search_left + int(fg_cols[0])
                final_right = search_left + int(fg_cols[-1]) + 1
            else:
                final_left, final_right = search_left, search_right
        else:
            final_left, final_right = left_bound, right_bound

        # 约束：不超出相邻投影谷底
        final_left = max(left_bound - max(2, int(char_spacing * 0.15)), final_left)
        final_right = min(right_bound + max(2, int(char_spacing * 0.15)), final_right)

        if final_right - final_left < 2:
            final_right = min(line_w, final_left + 2)

        results.append((final_left, final_right))

    return results


# ═══════════════════════════════════════════════════════════════
# 方案 B：迭代宽度正则化收敛
# ═══════════════════════════════════════════════════════════════

def method_b_width_regularized(line_gray, seeds, line_h, line_w, max_iter=20):
    """
    方案 B：投影谷底 + 宽度正则化迭代收敛。

    代价函数：
      cost(x) = w_p·proj[x] + w_e·edge[x]
              + w_wl·|left_width - median|/median
              + w_wr·|right_width - median|/median

    迭代过程：
      1. 投影谷底 → 初始边界 → 字符宽度 → 中位数
      2. 逐边界逐列搜索代价最小列
      3. 更新边界 → 更新宽度 → 更新中位数
      4. 所有边界移动 < 1px → 收敛

    特点：全局一致性好，利用镭雕等宽先验，迭代保证收敛。
    """
    n = len(seeds)
    if n < 2:
        return [(0, line_w) for _ in seeds]

    _, _, edge_g, col_fg, gap_signal = _compute_signals(line_gray, line_h, line_w)
    boundaries = _init_boundaries(seeds, col_fg, edge_g, gap_signal, line_w)
    boundaries = list(boundaries)  # mutable

    min_w = max(2, int(line_w / n / 4))

    for iteration in range(max_iter):
        widths = [boundaries[i + 1] - boundaries[i] for i in range(n)]
        w_median = float(np.median(widths))
        if w_median < 2:
            w_median = max(2.0, line_w / n)

        changed = 0

        for i in range(1, n):
            left_w_cur = boundaries[i] - boundaries[i - 1]
            right_w_cur = boundaries[i + 1] - boundaries[i]

            # 搜索窗口
            search_r = max(3, int(w_median * 0.35))
            lo = max(boundaries[i - 1] + min_w, boundaries[i] - search_r)
            hi = min(boundaries[i + 1] - min_w, boundaries[i] + search_r)

            if hi <= lo + 1:
                continue

            best_x = boundaries[i]
            best_cost = float('inf')

            for x in range(lo, hi + 1):
                new_left_w = x - boundaries[i - 1]
                new_right_w = boundaries[i + 1] - x

                w_dev_l = abs(new_left_w - w_median) / max(1, w_median)
                w_dev_r = abs(new_right_w - w_median) / max(1, w_median)

                cost = (col_fg[x] * 0.30 +
                        edge_g[x] * 0.20 +
                        w_dev_l * 0.25 +
                        w_dev_r * 0.25)

                if cost < best_cost:
                    best_cost = cost
                    best_x = x

            if abs(best_x - boundaries[i]) >= 1:
                boundaries[i] = best_x
                changed += 1

        if changed == 0:
            break

    return [(max(0, boundaries[i]), min(line_w, boundaries[i + 1]))
            for i in range(n)]


# ═══════════════════════════════════════════════════════════════
# 方案 C：动态规划全局最优
# ═══════════════════════════════════════════════════════════════

def method_c_dp_global(line_gray, seeds, line_h, line_w):
    """
    方案 C：动态规划全局最优分割。

    dp[i][x] = 前 i 个字符右边界在列 x 的最小累计代价
    转移：dp[i][x] = min_{y} { dp[i-1][y] + cost(y, x, i) }

    代价综合：边界谷深度 + 区域前景饱满度 + 宽度偏差。

    回溯得到全局最优边界。O(N·W²)，对 756px 行约 0.1s。
    """
    n = len(seeds)
    if n < 2:
        return [(0, line_w) for _ in seeds]

    _, _, edge_g, col_fg, gap_signal = _compute_signals(line_gray, line_h, line_w)
    boundaries_init = _init_boundaries(seeds, col_fg, edge_g, gap_signal, line_w)

    exp_w = max(3.0, line_w / n)
    min_w = max(1, int(exp_w / 4))
    max_w = min(line_w, int(exp_w * 2.5))

    step = max(1, line_w // 300)  # 自适应步长
    W = line_w

    # dp[i]: dict {x: (cost, prev_x)}
    dp = [{} for _ in range(n + 1)]
    dp[0][0] = (0.0, -1)

    for i in range(1, n + 1):
        seed_cx = seeds[i - 1][0]
        x_min = max(min_w * i, int(seed_cx - exp_w))
        x_max = min(W - min_w * (n - i), int(seed_cx + exp_w))

        for x in range(x_min, x_max + 1, step):
            best_cost = float('inf')
            best_prev = -1

            y_min = max(min_w * (i - 1), int(seed_cx - exp_w * 1.5))
            y_max = min(x - min_w, int(seed_cx - exp_w * 0.2))

            for y in range(y_min, y_max + 1, step):
                if y not in dp[i - 1]:
                    continue

                prev_cost, _ = dp[i - 1][y]
                char_w = x - y
                if char_w < min_w or char_w > max_w:
                    continue

                # 左边界谷深度
                b_cost = col_fg[min(W - 1, y)] * 0.25 + edge_g[min(W - 1, y)] * 0.15

                # 区域前景饱满度（高 = 好）
                fg_mean = col_fg[y:x].mean()
                r_cost = max(0, 0.15 - fg_mean) * 1.5  # 空洞惩罚

                # 宽度偏差
                w_cost = abs(char_w - exp_w) / max(1, exp_w) * 0.20

                # 与初始边界的距离（正则化，防止跑偏）
                init_boundary = boundaries_init[i] if i < n else W
                d_cost = abs(x - init_boundary) / max(1, exp_w) * 0.05

                cost = prev_cost + b_cost + r_cost + w_cost + d_cost

                if cost < best_cost:
                    best_cost = cost
                    best_prev = y

            if best_prev >= 0:
                dp[i][x] = (best_cost, best_prev)

    if not dp[n]:
        return [(max(0, boundaries_init[i]), min(line_w, boundaries_init[i + 1]))
                for i in range(n)]

    best_final = min(dp[n].keys(), key=lambda x: dp[n][x][0])

    boundaries = [0] * (n + 1)
    boundaries[n] = best_final
    for i in range(n, 0, -1):
        _, prev = dp[i][boundaries[i]]
        boundaries[i - 1] = prev

    return [(max(0, boundaries[i]), min(line_w, boundaries[i + 1]))
            for i in range(n)]


# ═══════════════════════════════════════════════════════════════
# 对比测试
# ═══════════════════════════════════════════════════════════════

def compare_all(line_gray, seeds, line_h, line_w):
    """运行三种方法并返回结果字典"""
    results = {}
    for name, func in [('A_射线搜索', method_a_cc_ray),
                        ('B_宽度正则化', method_b_width_regularized),
                        ('C_动态规划', method_c_dp_global)]:
        try:
            results[name] = func(line_gray, seeds, line_h, line_w)
        except Exception as e:
            results[name] = f"ERROR: {e}"
    return results


def draw_comparison(line_gray, seeds, results, line_idx=0):
    """
    绘制三种方法的水平对比图。
    布局：原图 → A → B → C，每行 80px 高，字符框 + 字符标注。
    返回 BGR numpy array。
    """
    h, w = line_gray.shape
    valid = [(k, v) for k, v in results.items() if isinstance(v, list)]
    if not valid:
        return None

    row_h = max(60, h)
    gap = 8
    total_h = row_h + len(valid) * (80 + gap)
    canvas = np.ones((total_h, w, 3), dtype=np.uint8) * 255

    # 原图
    canvas[0:h, 0:w] = cv2.cvtColor(line_gray, cv2.COLOR_GRAY2BGR)

    COLORS = [(220, 50, 50), (50, 140, 50), (50, 100, 220)]
    y_off = h + gap

    for mi, (name, boundaries) in enumerate(valid):
        cy = y_off + mi * (80 + gap)
        color = COLORS[mi % len(COLORS)]

        # 方法名
        cv2.putText(canvas, name, (5, cy + 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)

        # 字符框
        for ci, (left, right) in enumerate(boundaries):
            x1, x2 = max(0, left), min(w, right)
            cv2.rectangle(canvas, (x1, cy + 22), (x2, cy + 72), color, 1)
            if x2 - x1 > 6 and ci < len(seeds):
                tx = x1 + max(1, (x2 - x1) // 2 - 3)
                cv2.putText(canvas, seeds[ci][1], (tx, cy + 50),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)

    return canvas
