#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
event_classifier.py v0.1 — 明末世界运转引擎·纯规则事件分类器
灵感来源：知盈judger.py（28条正则匹配）+ 景华costume_classifier.py V1.1
设计原则：纯规则关键词匹配，零API消耗；关键词优先级（先具体后宽泛）；输出JSON索引

功能：
  输入事件描述文本 → 输出匹配的事件反应链 + 涉及的社会群体 + 相关人物卡
  为世界运转引擎提供"事件→规则→链条→人物"的自动匹配能力

用法：
  python3 event_classifier.py "北方某县辽饷加派，妖人出现传谣"
  python3 event_classifier.py --file event.txt
  python3 event_classifier.py --scan world_building/expanded/  # 批量扫描目录
"""

import json
import re
import sys
import os
from datetime import datetime
from pathlib import Path

# ============================================================
# 事件反应链关键词映射（13个，全覆盖）
# 格式：事件链名 → {"keywords": [具体短语, ...], "broad": [宽泛词, ...], "file": 文件名}
# 匹配优先级：先匹配具体短语，再匹配宽泛词
# ============================================================
EVENT_CHAINS = {
    "妖人异常者出现": {
        # v0.2补充：旧版只有"妖X"类词，导致"游方僧人传弥勒降世/白莲救世"这类
        # 明末真实教门事件完全漏检（2026-10-23端到端测试发现）。
        # 现补三类语汇：宗教符号 / 行为动作 / 官方罪名
        "keywords": [
            # 旧版保留
            "妖人", "妖僧", "妖言", "传谣", "末世劫", "异常者", "邪教", "妖党", "邪术",
            # 宗教符号（明末真实教门：白莲/闻香/无为/罗教/斋教）
            "弥勒", "白莲", "无生老母", "真空家乡", "龙华会", "闻香", "无为教", "罗教",
            "斋教", "香会", "教主", "末劫", "劫变", "三阳", "收圆",
            # 行为动作
            "传教", "说法", "聚众", "结社", "烧香", "念经", "吃斋", "拜师",
            "聚听", "夜聚晓散", "立会", "授符", "画符", "治病传道",
            # 官方罪名
            "妖言惑众", "左道乱政", "师巫邪术", "惑众", "煽惑", "异端",
        ],
        "broad": ["谣言", "迷信", "怪力乱神", "游方僧", "方士"],
        "file": "事件反应链_妖人异常者出现连锁反应_V1.0.md"
    },
    "崇祯求贤诏社会裂变": {
        "keywords": ["求贤诏", "求贤", "破格用人", "察举", "荐举", "用人唯才"],
        "broad": ["用人", "选拔", "人才"],
        "file": "事件反应链_崇祯求贤诏引发的社会连锁裂变_V2.0.md"
    },
    "海商走私被税监截获": {
        "keywords": ["海商", "走私", "税监", "市舶", "通番", "番货", "海贸"],
        "broad": ["贸易", "海外"],
        "file": "事件反应链_海商走私被税监截获的连锁反应_V1.0.md"
    },
    "清军入关": {
        "keywords": ["清军", "入关", "建州", "后金", "满洲", "辽东战事", "清兵", "八旗"],
        "broad": ["边患", "战事", "战争"],
        "file": "事件反应链_清军入关连锁反应_V1.0.md"
    },
    "灾荒": {
        "keywords": ["灾荒", "饥荒", "蝗灾", "旱灾", "水患", "歉收", "粮价飞涨", "大饥", "饿殍"],
        "broad": ["灾", "荒", "饥"],
        "file": "事件反应链_灾荒连锁反应_V1.0.md"
    },
    "矿税引发": {
        "keywords": ["矿税", "矿监", "开矿", "税使", "矿夫"],
        "broad": ["税", "矿"],
        "file": "事件反应链_矿税引发的连锁反应_V1.0.md"
    },
    "禁海": {
        "keywords": ["禁海", "海禁", "片板不许下海", "迁海"],
        "broad": ["海", "禁"],
        "file": "事件反应链_禁海连锁反应_V1.0.md"
    },
    "裁驿": {
        "keywords": ["裁驿", "裁撤驿站", "驿站裁撤", "驿递裁减"],
        "broad": ["驿站", "驿"],
        "file": "事件反应链_裁驿连锁反应_V1.0.md"
    },
    "辽饷加派": {
        "keywords": ["辽饷", "加派", "三饷", "催比", "由帖", "比限单", "饷银", "剿饷", "练饷"],
        "broad": ["赋税", "田赋", "征税"],
        "file": "事件反应链_辽饷加派连锁反应_V1.0.md"
    },
    "黄河决口": {
        "keywords": ["黄河决口", "河工", "决堤", "黄水", "漕运中断"],
        "broad": ["黄河", "河", "水"],
        "file": "事件反应链_黄河决口的连锁反应_V1.0.md"
    },
    "流民暴动": {
        "keywords": ["流民暴动", "民变", "流贼", "起义", "闯贼", "暴动", "造反", "聚众闹事"],
        "broad": ["流民", "变乱", "乱"],
        "file": "事件反应链_流民暴动连锁反应_V1.0.md"
    },
    "官员任免": {
        "keywords": ["官员任免", "调任", "升迁", "贬谪", "丁忧", "到任", "接印", "离任", "考绩", "吏部"],
        "broad": ["官", "任免", "换"],
        "file": "事件反应链_官员任免连锁反应_V1.0.md"
    },
}

# ============================================================
# 事件链 → 受影响群体映射（v0.2新增，用于交叉点检测）
# 目的：判断"双事件"到底是不是"真交叉"
#   假交叉：两条链同时存在，但作用于互不相干的人群 → 只是并行，不是扰动叠加
#   真交叉：两条链共享同一批人 → 第一个事件的后果会改变第二个事件的走向（这才是GAP-001的核心）
# 群体名必须与 SOCIAL_GROUPS 的key完全一致
# ============================================================
CHAIN_AFFECTED_GROUPS = {
    "妖人异常者出现": ["普通人/花户", "僧人/游方僧", "里正/保长", "读书人/生员", "官府/知县"],
    "崇祯求贤诏社会裂变": ["读书人/生员", "缙绅/乡宦", "官府/知县"],
    "海商走私被税监截获": ["商人", "宦官/太监", "官府/知县", "盐商"],
    "清军入关": ["军户/卫所", "官府/知县", "普通人/花户", "读书人/生员"],
    "灾荒": ["普通人/花户", "里正/保长", "商人", "官府/知县", "佃农"],
    "矿税引发": ["矿工", "商人", "宦官/太监", "普通人/花户"],
    "禁海": ["商人", "盐商", "官府/知县"],
    "裁驿": ["驿卒/流民", "官府/知县", "普通人/花户"],
    "辽饷加派": ["普通人/花户", "里正/保长", "官府/知县", "军户/卫所", "佃农"],
    "黄河决口": ["普通人/花户", "官府/知县", "漕工", "工匠"],
    "流民暴动": ["驿卒/流民", "普通人/花户", "官府/知县", "军户/卫所"],
    "官员任免": ["官府/知县", "缙绅/乡宦", "读书人/生员", "胥吏/书办"],
}

# ============================================================
# 社会反应规则关键词映射（21个群体，全覆盖）
# 格式：群体名 → {"keywords": [...], "file": 文件名}
# ============================================================
SOCIAL_GROUPS = {
    "普通人/花户": {
        "keywords": ["花户", "百姓", "庶民", "小民", "农户", "平民", "老百姓", "编户"],
        "file": "普通人花户遇到事件的反应模式_V1.0.md"
    },
    "里正/保长": {
        "keywords": ["里正", "保长", "甲首", "里长", "保甲", "乡约"],
        "file": "里正保长遇到事件的反应模式_V1.0.md"
    },
    "官府/知县": {
        "keywords": ["知县", "官府", "县衙", "太爷", "知州", "知府", "县尊", "正堂"],
        "file": "官府知县遇到事件的反应模式_V1.0.md"
    },
    "读书人/生员": {
        "keywords": ["生员", "秀才", "举人", "监生", "读书人", "儒生", "士子", "文人"],
        "file": "读书人生员遇到事件的反应模式_V1.0.md"
    },
    "商人": {
        "keywords": ["商人", "商贾", "粮商", "布商", "徽商", "晋商", "店铺", "掌柜"],
        "file": "商人遇到事件的反应模式_V1.0.md"
    },
    "军户/卫所": {
        "keywords": ["军户", "卫所", "千户", "百户", "官军", "军丁", "屯军"],
        "file": "军户卫所遇到事件的反应模式_V1.0.md"
    },
    "工匠": {
        "keywords": ["工匠", "匠户", "作坊", "匠人", "手艺"],
        "file": "工匠遇到事件的反应模式_V1.0.md"
    },
    "捕快/衙役": {
        "keywords": ["捕快", "衙役", "皂隶", "差役", "捕头", "快班"],
        "file": "捕快衙役遇到事件的反应模式_V1.0.md"
    },
    "佃农": {
        "keywords": ["佃农", "佃户", "长工", "短工", "佃田", "租种"],
        "file": "佃农遇到事件的反应模式_V1.0.md"
    },
    "矿工": {
        "keywords": ["矿工", "矿夫", "窑工", "煤夫"],
        "file": "矿工遇到事件的反应模式_V1.0.md"
    },
    "织工": {
        "keywords": ["织工", "机户", "织户", "机工", "染工"],
        "file": "织工遇到事件的反应模式_V1.0.md"
    },
    "盐商": {
        "keywords": ["盐商", "盐户", "灶户", "盐引", "盐课"],
        "file": "盐商遇到事件的反应模式_V1.0.md"
    },
    "漕工": {
        "keywords": ["漕工", "漕运", "运丁", "旗丁", "漕船", "运军"],
        "file": "漕工遇到事件的反应模式_V1.0.md"
    },
    "缙绅/乡宦": {
        "keywords": ["缙绅", "乡宦", "乡绅", "士绅", "优免", "官宦", "乡官"],
        "file": "缙绅乡宦遇到事件的反应模式_V1.0.md"
    },
    "驿卒/流民": {
        "keywords": ["驿卒", "流民", "逃荒", "灾民", "逃难", "流移"],
        "file": "驿卒流民遇到事件的反应模式_V1.0.md"
    },
    "僧人/游方僧": {
        "keywords": ["僧人", "游方僧", "和尚", "僧侣", "寺院", "寺庙", "比丘"],
        "file": "僧人游方僧遇到事件的反应模式_V1.0.md"
    },
    "宗族/家族": {
        "keywords": ["宗族", "家族", "族长", "祠堂", "宗亲", "族亲", "宗祠"],
        "file": "宗族家族遇到事件的反应模式_V1.0.md"
    },
    "宦官/太监": {
        "keywords": ["宦官", "太监", "阉党", "司礼监", "内监", "中官"],
        "file": "宦官太监遇到事件的反应模式_V1.0.md"
    },
    "宗室/藩王": {
        "keywords": ["宗室", "藩王", "王爷", "皇族", "亲王", "郡王"],
        "file": "宗室藩王遇到事件的反应模式_V1.0.md"
    },
    "胥吏/书办": {
        "keywords": ["胥吏", "书办", "户房", "刑房", "粮房", "典吏", "攒典"],
        "file": "胥吏书办遇到事件的反应模式_V1.0.md"
    },
}

# ============================================================
# 核心人物卡关键词映射（20个核心人物）
# 注：人物名直接匹配，无需复杂关键词
# ============================================================
CORE_CHARACTERS = {
    # 求贤诏线核心人物
    "崇祯": {"keywords": ["崇祯", "朱由检", "思宗", "陛下"], "role": "皇帝"},
    "周允修": {"keywords": ["周允修", "周知县"], "role": "知县"},
    "赵柱": {"keywords": ["赵柱", "赵里正"], "role": "里正"},
    "王老实": {"keywords": ["王老实"], "role": "花户"},
    "陈茂": {"keywords": ["陈茂", "陈粮商"], "role": "粮商"},
    "了空": {"keywords": ["了空", "游僧了空"], "role": "游方僧"},
    # 李自成线核心人物
    "李自成": {"keywords": ["李自成", "李鸿基", "闯将", "闯王"], "role": "驿卒/起义领袖"},
    "王二": {"keywords": ["王二"], "role": "流民"},
    # 其他核心人物（根据实际人物卡补充）
    # 注：以下为框架占位，实际人物名需根据参数卡目录补充
}


def classify_event(text, min_score=1):
    """
    对事件描述文本进行分类，返回匹配的事件链、社会群体、人物卡
    
    Args:
        text: 事件描述文本
        min_score: 最小匹配分数（默认1，即至少匹配1个关键词）
    
    Returns:
        dict: 分类结果
    """
    result = {
        "input_text": text[:200] + ("..." if len(text) > 200 else ""),
        "input_length": len(text),
        "timestamp": datetime.now().isoformat(),
        "matched_chains": [],
        "matched_groups": [],
        "matched_characters": [],
        "summary": {}
    }
    
    # 1. 匹配事件反应链
    for chain_name, chain_data in EVENT_CHAINS.items():
        score = 0
        matched_keywords = []
        # 先匹配具体短语（权重2）
        for kw in chain_data["keywords"]:
            count = text.count(kw)
            if count > 0:
                score += count * 2
                matched_keywords.append(f"{kw}×{count}")
        # 再匹配宽泛词（权重1）
        for kw in chain_data.get("broad", []):
            count = text.count(kw)
            if count > 0:
                score += count * 1
                matched_keywords.append(f"{kw}(宽泛)×{count}")
        if score >= min_score:
            result["matched_chains"].append({
                "chain": chain_name,
                "score": score,
                "matched_keywords": matched_keywords,
                "file": chain_data["file"]
            })
    
    # 按分数排序
    result["matched_chains"].sort(key=lambda x: x["score"], reverse=True)
    
    # 2. 匹配社会群体
    for group_name, group_data in SOCIAL_GROUPS.items():
        score = 0
        matched_keywords = []
        for kw in group_data["keywords"]:
            count = text.count(kw)
            if count > 0:
                score += count
                matched_keywords.append(f"{kw}×{count}")
        if score >= min_score:
            result["matched_groups"].append({
                "group": group_name,
                "score": score,
                "matched_keywords": matched_keywords,
                "file": group_data["file"]
            })
    
    result["matched_groups"].sort(key=lambda x: x["score"], reverse=True)
    
    # 3. 匹配核心人物
    for char_name, char_data in CORE_CHARACTERS.items():
        score = 0
        matched_keywords = []
        for kw in char_data["keywords"]:
            count = text.count(kw)
            if count > 0:
                score += count
                matched_keywords.append(f"{kw}×{count}")
        if score >= min_score:
            result["matched_characters"].append({
                "character": char_name,
                "role": char_data["role"],
                "score": score,
                "matched_keywords": matched_keywords
            })
    
    result["matched_characters"].sort(key=lambda x: x["score"], reverse=True)
    
    # 4. 摘要
    # v0.2：交叉点检测——不再只看"匹配到2条链"就算交叉，
    # 而是看两条链是否共享受影响群体（共享群体=真交叉，不共享=并行事件）
    cross_points = []
    if len(result["matched_chains"]) >= 2:
        chain_names = [c["chain"] for c in result["matched_chains"]]
        # 逐对取交集
        for i in range(len(chain_names)):
            for j in range(i + 1, len(chain_names)):
                g1 = set(CHAIN_AFFECTED_GROUPS.get(chain_names[i], []))
                g2 = set(CHAIN_AFFECTED_GROUPS.get(chain_names[j], []))
                shared = g1 & g2
                if shared:
                    # 再用文本中真实出现的群体过滤（提高精度）
                    text_groups = {g["group"] for g in result["matched_groups"]}
                    effective = shared & text_groups if text_groups else shared
                    cross_points.append({
                        "chain_a": chain_names[i],
                        "chain_b": chain_names[j],
                        "shared_groups": sorted(shared),
                        "active_in_text": sorted(effective),  # 文本中真实出现的交叉群体
                        "cross_strength": len(effective) if effective else len(shared),
                    })
        cross_points.sort(key=lambda x: x["cross_strength"], reverse=True)

    result["summary"] = {
        "total_chains_matched": len(result["matched_chains"]),
        "total_groups_matched": len(result["matched_groups"]),
        "total_characters_matched": len(result["matched_characters"]),
        "top_chain": result["matched_chains"][0]["chain"] if result["matched_chains"] else None,
        "top_group": result["matched_groups"][0]["group"] if result["matched_groups"] else None,
        # 真交叉=有共享群体；仅匹配2条链但无共享群体 → 判为并行事件，不算交叉
        "is_cross_event": len(cross_points) > 0,
        "cross_points": cross_points,
        "event_type": (
            "双事件真交叉" if cross_points
            else ("多事件并行(无共享人群)" if len(result["matched_chains"]) >= 2
                  else ("单事件" if result["matched_chains"] else "未匹配到已知事件链"))
        ),
    }
    
    return result


def scan_directory(dir_path, output_file=None):
    """
    批量扫描目录中的所有md文件，生成分类索引
    
    Args:
        dir_path: 目录路径
        output_file: 输出JSON文件路径（可选）
    """
    dir_path = Path(dir_path)
    if not dir_path.exists():
        print(f"错误：目录不存在 {dir_path}")
        return
    
    md_files = list(dir_path.rglob("*.md"))
    print(f"扫描目录：{dir_path}")
    print(f"找到 {len(md_files)} 个md文件")
    
    index = []
    stats = {"total": 0, "with_chain": 0, "with_group": 0, "cross_event": 0}
    chain_counts = {}
    group_counts = {}
    
    for i, md_file in enumerate(md_files):
        try:
            content = md_file.read_text(encoding="utf-8", errors="ignore")
            # 只取前3000字符做分类（节省时间，关键词匹配不需要全文）
            text_for_classify = content[:3000]
            result = classify_event(text_for_classify)
            result["file"] = str(md_file.relative_to(dir_path))
            result["file_size"] = len(content)
            index.append(result)
            
            stats["total"] += 1
            if result["matched_chains"]:
                stats["with_chain"] += 1
            if result["matched_groups"]:
                stats["with_group"] += 1
            if result["summary"]["is_cross_event"]:
                stats["cross_event"] += 1
            
            for c in result["matched_chains"]:
                chain_counts[c["chain"]] = chain_counts.get(c["chain"], 0) + 1
            for g in result["matched_groups"]:
                group_counts[g["group"]] = group_counts.get(g["group"], 0) + 1
            
            if (i + 1) % 100 == 0:
                print(f"  已处理 {i+1}/{len(md_files)}...")
        except Exception as e:
            print(f"  错误处理 {md_file}: {e}")
    
    # 输出统计
    print("\n" + "="*60)
    print("分类统计报告")
    print("="*60)
    print(f"总文件数：{stats['total']}")
    print(f"匹配到事件链：{stats['with_chain']} ({stats['with_chain']/stats['total']*100:.1f}%)")
    print(f"匹配到社会群体：{stats['with_group']} ({stats['with_group']/stats['total']*100:.1f}%)")
    print(f"双事件交叉：{stats['cross_event']} ({stats['cross_event']/stats['total']*100:.1f}%)")
    
    print("\n事件链分布：")
    for chain, count in sorted(chain_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {chain}: {count}篇")
    
    print("\n社会群体分布（前10）：")
    for group, count in sorted(group_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {group}: {count}篇")
    
    # 输出JSON索引
    if output_file:
        output = {
            "scan_time": datetime.now().isoformat(),
            "directory": str(dir_path),
            "stats": stats,
            "chain_distribution": chain_counts,
            "group_distribution": group_counts,
            "index": index
        }
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"\n分类索引已保存：{output_file}")
    
    return index


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("\n示例：")
        print('  python3 event_classifier.py "北方某县辽饷加派，妖人出现传谣"')
        print('  python3 event_classifier.py --scan world_building/expanded/')
        print('  python3 event_classifier.py --file event.txt')
        return
    
    arg = sys.argv[1]
    
    if arg == "--scan" and len(sys.argv) >= 3:
        dir_path = sys.argv[2]
        output_file = sys.argv[3] if len(sys.argv) >= 4 else None
        scan_directory(dir_path, output_file)
    
    elif arg == "--file" and len(sys.argv) >= 3:
        file_path = sys.argv[2]
        with open(file_path, "r", encoding="utf-8") as f:
            text = f.read()
        result = classify_event(text)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    
    else:
        # 直接传入事件描述文本
        text = " ".join(sys.argv[1:])
        result = classify_event(text)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
