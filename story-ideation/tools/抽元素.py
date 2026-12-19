#!/usr/bin/env python3
"""從元素庫抽「不搭的組合」候選：先定錨、再選原則，只在原則篩過的候選裡隨機抽。

只用 Python 標準庫。資料在 references/元素庫/作品.json 與 元素池.json，格式見同資料夾的 說明.md。

用法：
  python3 抽元素.py --錨 黑道 --原則 性質不符 [--維度 力量] [--欄位 地點] [--數量 10]
  python3 抽元素.py --錨 化學老師 --原則 能力不符
  python3 抽元素.py --錨 警察 --類型 警匪刑偵 --原則 類型不符 --欄位 行動
  python3 抽元素.py --錨 黑道 --錨性質 力量=暴力強勢,規矩=江湖犯罪 --原則 性質不符
  python3 抽元素.py --慣例 黑道犯罪
  python3 抽元素.py --檢查          # 檢查資料格式
"""
import argparse
import json
import os
import random
import sys

根 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "元素庫")

維度 = {
    "力量": ("暴力強勢", "溫柔照護"),
    "年齡": ("衰老", "幼小"),
    "規矩": ("體制守法", "江湖犯罪"),
    "位置": ("神聖莊嚴", "市井庸俗"),
    "氣質": ("陽剛", "陰柔"),
    "處境": ("教人", "被教"),
    "地位": ("上流", "底層"),
    "現實": ("日常", "超自然"),
}
能力詞 = set("格鬥 槍械 冷血狠勁 推理 說謊演戲 社交 談戀愛 讀書考試 烹飪 照顧人 醫療 法律 科技駭客 經商算錢 靈異通靈 體能運動 藝術表演 領導統御 隱忍 守規矩".split())
類型籃 = "黑道犯罪 警匪刑偵 恐怖靈異 懸疑推理 愛情 校園青春 職場 家庭倫理 復仇逆襲 古裝宮鬥 奇幻冒險".split()
欄位們 = ["角色", "地點", "阻礙", "行動", "理由"]


def 讀(檔名):
    路徑 = os.path.join(根, 檔名)
    if not os.path.exists(路徑):
        return []
    with open(路徑, encoding="utf-8") as f:
        return json.load(f)


def 載入():
    作品 = 讀("作品.json")
    元素 = []
    for w in 作品:
        for 欄, e in w["元素"].items():
            元素.append({**e, "欄位": 欄, "類型": [w["類型"]], "來源": w["作品"],
                       "慣例": 欄 in w.get("照類型", [])})
    for e in 讀("元素池.json"):
        # 元素池的「類型」是可以用在哪些類型，不是那些類型的慣例
        元素.append({**e, "來源": "元素池", "慣例": False})
    return 作品, 元素


# 相鄰類型：彼此的慣例本來就常一起出現（黑道對警察是本行的衝突，不算不搭）
相鄰 = [
    {"黑道犯罪", "警匪刑偵", "懸疑推理", "復仇逆襲"},
    {"恐怖靈異", "懸疑推理"},
    {"愛情", "校園青春", "家庭倫理"},
    {"職場", "復仇逆襲"},
    {"古裝宮鬥", "奇幻冒險"},
]


def 鄰近(類型們):
    結果 = set(類型們)
    for 組 in 相鄰:
        if 組 & set(類型們):
            結果 |= 組
    return 結果


def 本行(e, 錨類):
    """這個元素是錨的類型或相鄰類型照慣例會出現的東西。"""
    return e.get("慣例") and bool(set(e["類型"]) & 鄰近(錨類))


def 相反(值):
    for a, b in 維度.values():
        if 值 == a:
            return b
        if 值 == b:
            return a
    return None


def 找錨(元素, 名):
    """完全相同優先；否則找包含這個詞的元素，角色優先、字數最短的優先（最接近泛稱）。"""
    完全 = [e for e in 元素 if e["值"] == 名]
    if 完全:
        return 完全[0], False
    部分 = [e for e in 元素 if 名 in e["值"]]
    if not 部分:
        return None, False
    部分.sort(key=lambda e: (e["欄位"] != "角色", len(e["值"])))
    return 部分[0], True


def 印元素(e):
    性 = "、".join(f"{k}:{v}" for k, v in e.get("性質", {}).items())
    額外 = []
    for k in ("擅長", "不會", "需要"):
        if e.get(k):
            額外.append(f"{k}:{'/'.join(e[k])}")
    尾 = "；".join(x for x in [性, *額外] if x)
    return f"［{e['欄位']}］{e['值']}（{'/'.join(e['類型'])}；來源：{e['來源']}）" + (f"｛{尾}｝" if 尾 else "")


def 慣例(作品, 類型):
    print(f"== {類型} 的五元素慣例（取自照類型走的元素）==")
    for 欄 in 欄位們:
        值 = [w["元素"][欄]["值"] for w in 作品 if w["類型"] == 類型 and 欄 in w.get("照類型", [])]
        print(f"{欄}：" + ("；".join(值) if 值 else "（資料不足，用一般慣例）"))


def 範例(作品, 原則, 數=3):
    同 = [w for w in 作品 if w.get("亮點", {}).get("原則") == 原則]
    random.shuffle(同)
    if 同:
        print(f"\n== 同原則的成功範例（{原則}）==")
    for w in 同[:數]:
        h = w["亮點"]
        print(f"- {w['作品']}（{w['類型']}）：亮點在{h['元素']}，{h['說明']}")


def 檢查():
    作品, _ = 載入()
    池 = 讀("元素池.json")
    錯 = []

    def 驗(e, 處):
        for k, v in e.get("性質", {}).items():
            if k not in 維度 or v not in 維度[k]:
                錯.append(f"{處}：性質 {k}={v} 不在維度表")
        for k in ("擅長", "不會", "需要"):
            for x in e.get(k, []):
                if x not in 能力詞:
                    錯.append(f"{處}：能力詞「{x}」不在詞表")

    for w in 作品:
        if w.get("類型") not in 類型籃:
            錯.append(f"{w.get('作品')}：類型 {w.get('類型')} 不是籃子之一")
        for 欄 in 欄位們:
            if 欄 not in w.get("元素", {}):
                錯.append(f"{w.get('作品')}：缺{欄}")
            else:
                驗(w["元素"][欄], f"{w['作品']}.{欄}")
        h = w.get("亮點", {})
        if h.get("原則") not in ("性質不符", "能力不符", "類型不符", "假想現實"):
            錯.append(f"{w.get('作品')}：亮點原則 {h.get('原則')}")
    for e in 池:
        if e.get("欄位") not in 欄位們:
            錯.append(f"元素池 {e.get('值')}：欄位 {e.get('欄位')}")
        for t in e.get("類型", []):
            if t not in 類型籃:
                錯.append(f"元素池 {e.get('值')}：類型 {t}")
        驗(e, f"元素池 {e.get('值')}")
    print(f"作品 {len(作品)} 部，元素池 {len(池)} 個。")
    print("\n".join(錯) if 錯 else "格式檢查通過")
    return 1 if 錯 else 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--錨")
    p.add_argument("--錨性質", help="例如 力量=暴力強勢,規矩=江湖犯罪")
    p.add_argument("--類型", help="錨所屬的類型籃子")
    p.add_argument("--原則", choices=["性質不符", "能力不符", "類型不符"])
    p.add_argument("--維度", choices=list(維度))
    p.add_argument("--欄位", choices=欄位們)
    p.add_argument("--數量", type=int, default=10)
    p.add_argument("--種子", type=int)
    p.add_argument("--慣例", help="印出某個類型的五元素慣例")
    p.add_argument("--檢查", action="store_true")
    a = p.parse_args()
    if a.種子 is not None:
        random.seed(a.種子)
    if a.檢查:
        return 檢查()
    作品, 元素 = 載入()
    if a.慣例:
        慣例(作品, a.慣例)
        return 0
    if not (a.錨 and a.原則):
        p.error("需要 --錨 與 --原則（或用 --慣例、--檢查）")

    找到, 借用 = 找錨(元素, a.錨)
    if 找到 and 借用:
        # 借用相近元素的標記，但錨的名字維持創作者給的
        錨 = {**找到, "值": a.錨, "類型": 找到["類型"][:1], "來源": f"創作者（標記借用「{找到['值']}」）"}
    elif 找到:
        錨 = dict(找到)
    else:
        錨 = {"值": a.錨, "欄位": "角色", "類型": [a.類型] if a.類型 else [], "來源": "創作者"}
    if a.錨性質:
        錨["性質"] = dict(x.split("=") for x in a.錨性質.split(","))
    if a.類型:
        錨["類型"] = [a.類型]
    print("== 錨 ==\n" + 印元素(錨))

    候選 = [e for e in 元素 if e["值"] != 錨["值"]]
    if 錨.get("類型") and a.原則 != "能力不符":
        # 本行的慣例不算不搭，先排除
        候選 = [e for e in 候選 if not 本行(e, 錨["類型"])]
    if a.欄位:
        候選 = [e for e in 候選 if e["欄位"] == a.欄位]

    if a.原則 == "性質不符":
        錨性 = 錨.get("性質", {})
        要看 = [a.維度] if a.維度 else list(錨性)
        要看 = [d for d in 要看 if d in 錨性]
        if not 要看:
            print("\n錨沒有標性質，請用 --錨性質 給，例如 --錨性質 力量=暴力強勢")
            return 1
        結果 = []
        for e in 候選:
            for d in 要看:
                if e.get("性質", {}).get(d) == 相反(錨性[d]):
                    結果.append((d, e))
                    break
        print(f"\n== 性質不符：{'、'.join(f'{d}（{錨性[d]}↔{相反(錨性[d])}）' for d in 要看)} ==")
    elif a.原則 == "能力不符":
        結果 = []
        if 錨["欄位"] == "角色":
            不會 = set(錨.get("不會", []))
            擅長 = set(錨.get("擅長", []))
            for e in 候選:
                if e["欄位"] != "行動" or not e.get("需要"):
                    continue
                需 = set(e["需要"])
                if (不會 & 需) or (擅長 and not (擅長 & 需)):
                    結果.append(("需要：" + "/".join(e["需要"]), e))
        else:
            需 = set(錨.get("需要", []))
            for e in 候選:
                if e["欄位"] == "角色" and 需 & set(e.get("不會", [])):
                    結果.append(("不會：" + "/".join(需 & set(e["不會"])), e))
        print("\n== 能力不符 ==")
    else:
        錨類 = set(錨.get("類型", []))
        if not 錨類:
            print("\n類型不符需要知道錨的類型，請加 --類型")
            return 1
        # 只取別的類型「照慣例走」的元素：要借的是那個類型的招牌，不是別部作品的亮點
        結果 = [("來自" + "/".join(e["類型"]), e) for e in 候選
              if e.get("慣例") and not (set(e["類型"]) & 鄰近(錨類))]
        print(f"\n== 類型不符（錨在：{'/'.join(錨類)}）==")

    random.shuffle(結果)
    if a.原則 == "類型不符" and 錨.get("性質"):
        # 和錨性質相反的排前面，不搭得更明顯
        錨性 = 錨["性質"]
        結果.sort(key=lambda t: not any(t[1].get("性質", {}).get(d) == 相反(v) for d, v in 錨性.items()))
    if not 結果:
        print("沒有符合的候選；換一個維度、欄位或原則再抽。")
    for 理由, e in 結果[: a.數量]:
        print(f"- {印元素(e)}　←{理由}")
    print(f"\n（符合原則的候選共 {len(結果)} 個，隨機列出 {min(len(結果), a.數量)} 個。接著用三關篩：加分、長成戲、兌現類型，加上說得出「所以他做了什麼」。）")
    範例(作品, a.原則)
    if 錨.get("類型"):
        print()
        慣例(作品, 錨["類型"][0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
