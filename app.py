import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import streamlit as st

# 自動檢查並下載開源繁體中文字體，確保雲端 Linux 主機正常顯示中文
font_path = "NotoSansTC-Regular.ttf"
if not os.path.exists(font_path):
    url = "https://github.com"
    urllib.request.urlretrieve(url, font_path)

font_manager.fontManager.addfont(font_path)
# 設定 Matplotlib 使用系統安裝的繁體中文字體
plt.rcParams["font.sans-serif"] = [
    "Noto Sans CJK TC",
    "Noto Sans CJK JP",
    "Microsoft JhengHei",
    "PingFang TC",
    "sans-serif",
]
plt.rcParams["axes.unicode_minus"] = False


# 設定網頁標題與版面
st.set_page_config(page_title="離散數學：台中公車路網演算法視覺化", layout="wide")
st.title("🚌 離散數學專題：台中公車路網走訪與最短時間模擬器")
st.markdown(
    "結合 **加權圖資料結構（相鄰矩陣/串列）** 與 **演算法動態展示（BFS / DFS / Dijkstra）**"
)


# 1. 建立台中公車精選路網 (格式: 起點, 終點, 預估行車時間(分鐘), 代表公車路線)
def create_taichung_bus_graph():
    G = nx.Graph()
    bus_edges = [
        # 東區與市中心核心
        ("LaLaport", "台中火車站", 6, "280/286路"),
        ("LaLaport", "一中商圈", 12, "50/81路"),
        ("台中火車站", "一中商圈", 8, "35/300路"),
        ("台中火車站", "科博館", 15, "300/304路"),
        ("台中火車站", "勤美誠品", 14, "27/51路"),
        ("一中商圈", "科博館", 12, "35/70路"),
        # 西區與七期轉運核心
        ("科博館", "勤美誠品", 6, "51/72路"),
        ("科博館", "新光/遠百", 10, "300/304路"),
        ("勤美誠品", "高鐵台中站", 24, "159路"),
        ("新光/遠百", "秋紅谷", 4, "300/304路"),
        ("新光/遠百", "逢甲夜市", 12, "35/354路"),
        ("秋紅谷", "逢甲夜市", 10, "28/54路"),
        # 西屯、海線與高鐵外圍幹線
        ("秋紅谷", "東海大學", 15, "300/304路"),
        ("秋紅谷", "高鐵台中站", 22, "160路"),
        ("台中火車站", "高鐵台中站", 28, "82/158路"),
        ("逢甲夜市", "高鐵台中站", 25, "160路"),
        ("東海大學", "大甲鎮瀾宮", 45, "305路"),
        ("秋紅谷", "大甲鎮瀾宮", 50, "154/659路"),
    ]
    for u, v, w, route in bus_edges:
        G.add_edge(u, v, weight=w, route=route)
    return G


# 固定台中 11 個站點相對地理位置 (擴大間距版本，適合 node_size=2600)
FIXED_POS = {
    "大甲鎮瀾宮": (-1.0, 4.5),  # 最西北方海線
    "東海大學": (-0.8, 2.2),  # 西側大肚山
    "逢甲夜市": (1.6, 4.3),  # 北側西屯區
    "秋紅谷": (1.2, 1.8),  # 七期轉運核心（與新光拉開距離）
    "新光/遠百": (2.5, 3.0),  # 台灣大道中段
    "科博館": (4.0, 3.0),  # 西區北側
    "勤美誠品": (3.8, 1.5),  # 草悟道南側
    "一中商圈": (5.5, 4.0),  # 北區核心
    "台中火車站": (5.8, 2.0),  # 中區交通樞紐
    "LaLaport": (7.3, 2.4),  # 東區新地標
    "高鐵台中站": (3.2, 0.0),  # 最南端烏日區
}


G = create_taichung_bus_graph()
nodes = list(G.nodes())

# 2. 側邊欄控制區
st.sidebar.header("⚙️ 專題控制台")

algo_choice = st.sidebar.selectbox(
    "1. 選擇離散數學演算法",
    [
        "Dijkstra 最短時間路徑 (考慮行車分鐘數)",
        "BFS 廣度優先搜尋 (最少經過站數 / Queue)",
        "DFS 深度優先搜尋 (深入探索路線 / Stack)",
    ],
)

start_node = st.sidebar.selectbox("2. 選擇出發站 (Start Vertex)", nodes, index=0)
end_node = st.sidebar.selectbox(
    "3. 選擇目的地 (Target Vertex)", nodes, index=len(nodes) - 1
)
speed = st.sidebar.slider("4. 動畫播放速度 (秒)", 0.1, 1.5, 0.5, 0.1)

run_btn = st.sidebar.button("▶️ 開始規劃公車路線", type="primary")


# 3. 繪圖函式
def draw_graph(G, visited=None, current=None, path_edges=None):
    if visited is None:
        visited = set()
    if path_edges is None:
        path_edges = []

    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    pos = {n: FIXED_POS[n] for n in G.nodes()}

    # 決定每個站點的顏色
    node_colors = []
    for node in G.nodes():
        if node == current:
            node_colors.append("#FFD700")  # 黃色：目前正在探索的站點
        elif node == start_node:
            node_colors.append("#90EE90")  # 淺綠：起點站
        elif node == end_node:
            node_colors.append("#FFA07A")  # 淺橘：終點站
        elif node in visited:
            node_colors.append("#87CEFA")  # 淺藍：已走訪過的站點
        else:
            node_colors.append("#E8E8E8")  # 灰色：尚未走訪

    # 畫出所有公車路線（邊）
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#CCCCCC", width=2.2)

    # 突顯最終找到的最佳路線（粗紅線）
    if path_edges:
        nx.draw_networkx_edges(
            G, pos, edgelist=path_edges, ax=ax, edge_color="#FF4B4B", width=4.5
        )

    # 畫出站點圓圈與站名
    nx.draw_networkx_nodes(
        G,
        pos,
        ax=ax,
        node_color=node_colors,
        node_size=2600,
        edgecolors="#333333",
        linewidths=2,
    )
    nx.draw_networkx_labels(
        G, pos, ax=ax, font_size=8.5, font_weight="bold"
    )

    

    # 組合邊的標籤：「公車路線 + 行車時間」
    edge_labels = {
        (u, v): f"{data['route']}\n({data['weight']}分)"
        for u, v, data in G.edges(data=True)
    }
    nx.draw_networkx_edge_labels(
        G,
        pos,
        edge_labels=edge_labels,
        ax=ax,
        font_size=7.5,
        font_color="#1E3A8A",
        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.82),
    )

    ax.margins(0.12)
    ax.set_axis_off()
    plt.tight_layout()
    return fig


# 4. 演算法逐步生成器 (Yield 每一步的狀態以產生動畫)
def bfs_steps(G, start, target):
    visited = set([start])
    queue = [(start, [start])]
    while queue:
        curr, path = queue.pop(0)
        yield visited, curr, []
        if curr == target:
            path_edges = list(zip(path, path[1:]))
            yield visited, curr, path_edges
            return
        for neighbor in sorted(G.neighbors(curr)):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
    yield visited, None, []


def dfs_steps(G, start, target):
    visited = set()
    stack = [(start, [start])]
    while stack:
        curr, path = stack.pop()
        if curr not in visited:
            visited.add(curr)
            yield visited, curr, []
            if curr == target:
                path_edges = list(zip(path, path[1:]))
                yield visited, curr, path_edges
                return
            for neighbor in sorted(G.neighbors(curr), reverse=True):
                if neighbor not in visited:
                    stack.append((neighbor, path + [neighbor]))
    yield visited, None, []


def dijkstra_steps(G, start, target):
    unvisited = set(G.nodes())
    distances = {node: float("inf") for node in G.nodes()}
    previous = {node: None for node in G.nodes()}
    distances[start] = 0
    visited = set()

    while unvisited:
        curr = min(unvisited, key=lambda node: distances[node])
        if distances[curr] == float("inf"):
            break
        unvisited.remove(curr)
        visited.add(curr)
        yield visited, curr, []

        if curr == target:
            path = []
            while curr is not None:
                path.insert(0, curr)
                curr = previous[curr]
            path_edges = list(zip(path, path[1:]))
            yield visited, target, path_edges
            return

        for neighbor in G.neighbors(curr):
            if neighbor in unvisited:
                weight = G[curr][neighbor]["weight"]
                new_dist = distances[curr] + weight
                if new_dist < distances[neighbor]:
                    distances[neighbor] = new_dist
                    previous[neighbor] = curr
    yield visited, None, []


# 5. 主畫面配置：左側路網畫布、右側搭乘指引與數據
col1, col2 = st.columns([1.5, 1])

with col1:
    st.subheader("🗺️ 台中精選公車路網圖 (11 大核心站點)")
    plot_placeholder = st.empty()
    st.caption(
        "圖例：🟢 出發站 | 🟠 目的地 | 🟡 目前搜尋站點 | 🔵 已走訪站點 | 🔴 推薦搭乘路線"
    )

with col2:
    st.subheader("📋 路線規劃與演算法狀態")
    status_placeholder = st.empty()
    metric_col1, metric_col2 = st.columns(2)
    visited_metric = metric_col1.empty()
    cost_metric = metric_col2.empty()
    log_placeholder = st.empty()
    route_guide_placeholder = st.empty()

# 初始畫面渲染
fig = draw_graph(G)
plot_placeholder.pyplot(fig)
plt.close(fig)
visited_metric.metric("已探索站點數 |V|", "0")
cost_metric.metric("預估總行車時間", "-")
status_placeholder.info("👈 請在左側選擇起訖站與演算法，點擊「開始規劃公車路線」")

# 點擊按鈕後執行動畫
if run_btn:
    if start_node == end_node:
        status_placeholder.warning("⚠️ 出發站與目的地相同，步行即可抵達！")
    else:
        if "BFS" in algo_choice:
            steps = bfs_steps(G, start_node, end_node)
        elif "DFS" in algo_choice:
            steps = dfs_steps(G, start_node, end_node)
        else:
            steps = dijkstra_steps(G, start_node, end_node)

        visit_order = []
        for visited, curr, path_edges in steps:
            if curr and curr not in visit_order:
                visit_order.append(curr)

            # 更新圖表
            fig = draw_graph(
                G, visited=visited, current=curr, path_edges=path_edges
            )
            plot_placeholder.pyplot(fig)
            plt.close(fig)

            # 更新數據
            visited_metric.metric("已探索站點數", f"{len(visited)} / {len(nodes)} 站")
            log_placeholder.markdown(
                f"**演算法搜尋順序：** `{' ➔ '.join(visit_order)}`"
            )

            if path_edges:
                total_time = sum(G[u][v]["weight"] for u, v in path_edges)
                cost_metric.metric("預估總行車時間", f"{total_time} 分鐘")
                status_placeholder.success(
                    f"✅ 規劃完成！從 **{start_node}** 到 **{end_node}** 共經過 {len(path_edges)} 段路線。"
                )

                # 產生分段搭乘建議清單
                guide_lines = ["**🚌 建議轉乘搭乘步驟：**"]
                for idx, (u, v) in enumerate(path_edges, 1):
                    bus_num = G[u][v]["route"]
                    mins = G[u][v]["weight"]
                    guide_lines.append(
                        f"{idx}. 從 **{u}** 搭乘 `[{bus_num}]` 前往 **{v}**（約 {mins} 分鐘）"
                    )
                route_guide_placeholder.markdown("\n".join(guide_lines))
            else:
                status_placeholder.warning(f"🔍 正在搜尋 **{curr}** 周邊的公車轉乘路線...")

            time.sleep(speed)

# 6. 離散數學加分區：顯示背後的資料結構
st.divider()
st.subheader("🧮 離散數學理論對應：公車路網的圖論表示法")
st.markdown(
    "在離散數學中，整個公車系統可視為一個無向加權圖 $G = (V, E)$，其中頂點 $|V| = 11$ 個站點，邊 $|E| = 18$ 條路線："
)

ds_col1, ds_col2 = st.columns(2)

with ds_col1:
    st.markdown("**1. 加權相鄰矩陣 (Weighted Adjacency Matrix)**")
    st.caption("數值代表兩站之間的行車分鐘數，0 代表無直達公車路線")
    adj_matrix = nx.to_pandas_adjacency(G, dtype=int)
    st.dataframe(adj_matrix, use_container_width=True)

with ds_col2:
    st.markdown("**2. 相鄰串列 (Adjacency List)**")
    st.caption("記錄每個站點可直接搭乘公車抵達的相鄰站點與時間")
    adj_list = {
        node: [
            f"{nbr} ({G[node][nbr]['route']}, {G[node][nbr]['weight']}分)"
            for nbr in sorted(G.neighbors(node))
        ]
        for node in sorted(G.nodes())
    }
    st.json(adj_list)
