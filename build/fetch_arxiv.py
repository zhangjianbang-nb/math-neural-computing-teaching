#!/usr/bin/env python3
"""批量核验 arXiv 元数据（标题/年份/作者/摘要）。只读网络，不改站点数据。"""
import json
import re
import subprocess
import sys
import urllib.parse
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom"}

IDS = [
    # 数学基础 / 理论
    "1806.07572", "1806.08734", "1610.01145", "2104.13478", "1803.00567",
    # 架构 / 等变 / 算子
    "1602.07576", "2102.09844", "2101.03164", "1910.03193", "2010.08895",
    "2108.08481", "2404.19756", "1706.03762", "2006.16236", "2001.04451",
    "2006.04768", "2009.14794", "2004.05150", "1904.10509", "2312.00752",
    "2405.21060", "1701.06538", "2101.03961",
    # 生成式
    "1312.6114", "1406.2661", "1503.03585", "2006.11239", "2011.13456",
    "2210.02747", "2209.03003", "2209.15571", "2106.01357", "2302.05872",
    "1806.07366", "1711.10561", "1906.01563", "1712.09707",
    "2112.10752", "2212.09748", "2207.12598", "2303.01469", "2202.00512",
    "2403.03206", "2206.00927", "2010.02502", "1701.07875",
    # 效率 / 系统 / 硬件
    "1506.02626", "1712.05877", "2208.07339", "2205.14135", "2307.08691",
    "2407.08608", "2210.17323", "2305.14314", "2309.06180", "1909.08053",
    "1802.04799", "2002.11054", "2402.17764", "2312.07104", "2501.01005",
    "2412.19437", "2502.11089", "2412.06464",
    # 架构设计
    "1512.03385", "1502.03167", "1607.06450", "1207.0580",
    "1502.01852", "1801.04381", "2010.11929", "2201.03545",
]


def fetch(ids):
    q = "https://export.arxiv.org/api/query?id_list=" + ",".join(ids) + "&max_results=100"
    raw = subprocess.run(
        ["curl", "-sS", "--max-time", "60", "--noproxy", "*", q],
        capture_output=True, text=True, check=True).stdout
    root = ET.fromstring(raw)
    out = {}
    for e in root.findall("a:entry", NS):
        aid = re.sub(r"v\d+$", "", e.find("a:id", NS).text.rsplit("/", 1)[-1])
        title = re.sub(r"\s+", " ", e.find("a:title", NS).text).strip()
        year = e.find("a:published", NS).text[:4]
        authors = [a.find("a:name", NS).text for a in e.findall("a:author", NS)]
        summ = re.sub(r"\s+", " ", e.find("a:summary", NS).text).strip()
        out[aid] = {"title": title, "year": year, "authors": authors, "summary": summ[:400]}
    return out


def main():
    all_out = {}
    for i in range(0, len(IDS), 40):
        chunk = IDS[i:i + 40]
        try:
            all_out.update(fetch(chunk))
        except Exception as ex:
            print("FAIL chunk", chunk[:2], ex, file=sys.stderr)
    with open("build/arxiv_meta.json", "w", encoding="utf-8") as f:
        json.dump(all_out, f, ensure_ascii=False, indent=2)
    print("fetched", len(all_out), "of", len(IDS))
    for aid in IDS:
        m = all_out.get(aid)
        if not m:
            print("MISSING", aid)
        else:
            print(f"{aid}\t{m['year']}\t{m['title'][:90]}")


if __name__ == "__main__":
    main()
