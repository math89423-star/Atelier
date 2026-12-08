#!/usr/bin/env python3
"""audit_docx.py — 学术稿结构化审查（python-docx）

用法:
  python audit_docx.py <docx>                # 打印全部指标
  python audit_docx.py <docx> --template T   # 同时对比模板的页边距

输出为纯文本，供人读也供脚本判。
"""
import sys, re, json
from docx import Document
from docx.oxml.ns import qn
from collections import Counter

def cm(v):
    return round(v/914400*2.54, 2) if v is not None else None

def zh_len(t):
    return len(re.findall(r'[\u4e00-\u9fff]', t))

def main(path, template=None):
    d = Document(path)
    out = {}
    s = d.sections[0]
    out["页面cm"] = {k: cm(getattr(s, k)) for k in ("top_margin","bottom_margin","left_margin","right_margin")}
    out["页面cm"]["宽高"] = (cm(s.page_width), cm(s.page_height))

    paras = [p.text.strip() for p in d.paragraphs]
    body = "\n".join(paras)
    out["段落数"] = len([p for p in paras if p])
    out["中文字数"] = sum(zh_len(p) for p in paras)
    out["表格数"] = len(d.tables)
    out["图片数"] = len(d.inline_shapes)

    # 字体对
    pairs = Counter()
    sizes = Counter()
    ls = Counter()
    for p in d.paragraphs:
        if not p.text.strip(): continue
        for r in p.runs[:2]:
            rPr = r._element.rPr
            if rPr is None: pairs["无rPr"] += 1; continue
            rf = rPr.find(qn('w:rFonts'))
            pairs[(rf.get(qn('w:ascii')) if rf is not None else None,
                   rf.get(qn('w:eastAsia')) if rf is not None else None)] += 1
            sizes[r.font.size.pt if r.font.size else None] += 1
        ls[p.paragraph_format.line_spacing] += 1
    out["字体对(西文,中文)"] = pairs.most_common(5)
    out["字号"] = sizes.most_common(5)
    out["行距"] = ls.most_common(5)

    # 表格边框
    borders = []
    for t in d.tables:
        x = t._tbl.xml
        vals = re.findall(r'<w:(top|bottom|left|right|insideH|insideV)\b[^/]*w:val="(\w+)"', x)
        borders.append(sorted(set(v for _, v in vals)) if vals else ["未定义"])
    out["表格边框取值"] = borders

    # 题注
    figs = [p for p in paras if re.match(r'^图\s*\d', p)]
    tabs = [p for p in paras if re.match(r'^表\s*\d', p)]
    out["图题"] = figs[:8]
    out["表题"] = tabs[:8]

    # 引用
    cites = re.findall(r'\[\s*(\d+)\s*\]', body)
    out["引用标记数"] = len(cites)
    out["引用最大编号"] = max((int(c) for c in cites), default=0)
    out["有[REF]占位"] = "[REF]" in body
    out["有脚注式引用"] = bool(re.search(r'\[\^\d+\]', body))

    # 参考文献
    idx = [i for i,p in enumerate(paras) if p.replace(" ","") == "参考文献"]
    if idx:
        tail = paras[idx[-1]+1:]
        refs = []
        for p in tail:
            if re.match(r'^(附\s*录|致\s*谢|附录)', p): break
            if p: refs.append(p)
        out["参考文献条数"] = len(refs)
        yrs = [int(y) for y in re.findall(r'\b(19\d{2}|20\d{2})\b', "\n".join(refs))]
        out["文献年份<2020"] = sum(1 for y in yrs if y < 2020)
        types = Counter(re.findall(r'\[(J|D|C|M|P|S|R|N|EB/OL|J/OL)\]', "\n".join(refs)))
        out["文献类型"] = types.most_common()
        out["外文条目粗判"] = sum(1 for r in refs if re.search(r'[A-Za-z]{4,}', r) and not re.search(r'[\u4e00-\u9fff]', r))

    # 分章
    marks = [(i,p) for i,p in enumerate(paras) if re.match(r'^[一二三四五六七八九十]+、', p)]
    if marks:
        end_ref = idx[-1] if idx else len(paras)
        chap = []
        for k,(i,tp) in enumerate(marks):
            e = marks[k+1][0] if k+1 < len(marks) else end_ref
            chap.append((tp[:30], sum(zh_len(x) for x in paras[i:e])))
        out["分章字数"] = chap

    # 摘要/关键词
    for i,p in enumerate(paras):
        if p == "摘要":
            out["摘要中文字数"] = zh_len("".join(paras[i+1:i+3]))
        if p.startswith("关键词"):
            out["关键词"] = p[:80]

    if template:
        td = Document(template)
        ts = td.sections[0]
        out["模板页面cm"] = {k: cm(getattr(ts, k)) for k in ("top_margin","bottom_margin","left_margin","right_margin")}

    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(1)
    tpl = a[a.index("--template")+1] if "--template" in a else None
    main(a[0], tpl)
