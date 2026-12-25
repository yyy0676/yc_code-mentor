"""只读检查中文正文，不改写原文。"""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
han = r"[\u3400-\u9fff]"
bad = re.compile(r"[\u2018\u2019\u201c\u201d\uff08\uff09\uff01\uff1f\u2014\u2026]|\.{4,}|\.\.\.。|"
                 + han + r" +[A-Za-z0-9]|[A-Za-z0-9] +" + han +
                 "|" + han + r"[,;:]|[,;:]" + han + "|" + han + r"\.(?!\.)")
hits = 0
for path in root.rglob("*.md"):
    if not path.resolve().is_relative_to(root):
        continue
    fence = False
    for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if line.strip().startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence or line.startswith(("name: ", "description: ", "ID: ", "项目:", "类型:",
                                     "状态:", "标签:", "关联:", "证据:", "类别:")):
            continue
        line = re.sub(r"`[^`]*`|https?://\S+", "", line)
        if bad.search(line):
            print(path.relative_to(root), i, bad.search(line).group())
            hits += 1
print(f"需复核{hits}处。")
raise SystemExit(int(hits > 0))
