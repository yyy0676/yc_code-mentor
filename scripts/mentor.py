"""本地笔记索引和源码比对。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
MEM = ROOT / "memory"
DIRS = ("projects", "progress", "user", "feedback", "evolution")
KEYS = ("ID", "项目", "类型", "状态", "标签", "关联", "证据", "类别")


def local(name):
    path = (MEM / name).resolve()
    path.relative_to(MEM)
    return path


def write_json(path, obj):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8",
                                     delete=False) as fp:
        json.dump(obj, fp, ensure_ascii=False, indent=2)
    try:
        os.replace(fp.name, path)
    finally:
        if Path(fp.name).exists():
            Path(fp.name).unlink()


def init():
    for d in DIRS:
        local(d).mkdir(parents=True, exist_ok=True)
    entry = local("INDEX.md")
    if not entry.exists():
        entry.write_text("# 记忆入口\n\n## 项目与进度\n\n## 未完成任务\n", encoding="utf-8")


def notes():
    rows, bodies = {}, {}
    for d in DIRS:
        for path in sorted(local(d).rglob("*.md")):
            path = local(path)
            body = path.read_text(encoding="utf-8-sig")
            lines = body.splitlines()
            if not lines or not lines[0].startswith("# "):
                raise ValueError(f"缺少标题，见{path}")
            row = {"title": lines[0][2:], "path": path.relative_to(MEM).as_posix()}
            for line in lines[1:]:
                key, sep, value = line.partition(":")
                if not sep or key not in KEYS:
                    break
                row[key] = value.strip()
            if any(not row.get(k) for k in KEYS[:4]):
                raise ValueError(f"缺少必填字段，见{path}")
            uid = row["ID"]
            if not re.fullmatch("[a-z0-9_-]+", uid) or uid in rows:
                raise ValueError(f"ID不合规或重复，见{path}")
            if row["类型"] == "反馈" and not row.get("类别"):
                raise ValueError(f"缺少反馈类别，见{path}")
            row["引用者"] = []
            rows[uid], bodies[uid] = row, body
    for uid, row in rows.items():
        for ref in row.get("关联", "").split():
            if ref not in rows or rows[ref]["项目"] != row["项目"]:
                raise ValueError(f"{uid}的关联缺失或跨项目，检查{ref}")
            rows[ref]["引用者"].append(uid)
    write_json(local("index.json"), rows)
    return rows, bodies


def git_info(root):
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), "rev-parse",
             "--abbrev-ref", "HEAD"], capture_output=True, timeout=8, check=True)
        head = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True, timeout=8, check=True)
        return [v.stdout.decode("utf-8", "replace").strip() for v in (result, head)]
    except (OSError, subprocess.SubprocessError):
        return None


def snapshot(name, accept):
    spec = local(name)
    if spec.suffix != ".json" or spec.parent == MEM or spec.name.endswith(".baseline.json"):
        raise ValueError("请指定项目下的清单文件")
    cfg = json.loads(spec.read_text(encoding="utf-8-sig"))
    baseline = local(spec.with_suffix(".baseline.json"))
    old = json.loads(baseline.read_text(encoding="utf-8")) if baseline.exists() else {}
    new = {"context": cfg["context"]}
    if not cfg["roots"] or set(cfg["roots"]) != set(cfg["files"]):
        raise ValueError("仓库和文件清单不匹配")
    missing = []
    for repo, folder in cfg["roots"].items():
        root = Path(folder)
        if not root.is_absolute() or not root.is_dir() or not cfg["files"][repo]:
            raise ValueError("检查仓库绝对路径和文件清单")
        root = root.resolve()
        new["repo/" + repo] = [str(root), git_info(root)]
        for rel in cfg["files"][repo]:
            if Path(rel).is_absolute():
                raise ValueError("请使用仓库相对路径")
            path = (root / rel).resolve()
            path.relative_to(root)
            key = "file/" + repo + "/" + rel
            if not path.is_file():
                missing.append(key)
                continue
            digest = hashlib.sha256()
            with path.open("rb") as fp:
                for block in iter(lambda: fp.read(131072), b""):
                    digest.update(block)
            new[key] = digest.hexdigest()
    changes = sorted(k for k in old.keys() | new.keys()
                     if k not in old or k not in new or old[k] != new[k])
    if accept:
        if missing:
            raise ValueError(f"文件缺失，未更新基线{missing}")
        write_json(baseline, new)
    return {"变化": changes, "缺失": missing, "已更新基线": accept}


def run():
    cli = argparse.ArgumentParser()
    sub = cli.add_subparsers(dest="action", required=True)
    for act in ("init", "index", "check"):
        sub.add_parser(act)
    for act in ("scan", "accept"):
        sub.add_parser(act).add_argument("spec")
    for act in ("feedback", "find"):
        parser = sub.add_parser(act)
        parser.add_argument("project")
        if act == "find":
            parser.add_argument("terms", nargs="+")
    args = cli.parse_args()
    if MEM.resolve() != MEM:
        raise ValueError("记忆根目录不能重定向")
    init()
    if args.action == "init":
        return "记忆入口已就绪"
    if args.action in ("scan", "accept"):
        return snapshot(args.spec, args.action == "accept")
    rows, bodies = notes()
    if args.action in ("check", "index"):
        return {"有效记录": len(rows)}
    matches = [r for r in rows.values() if r["项目"] == args.project]
    if args.action == "feedback":
        counts = Counter(r["类别"] for r in matches
                         if r["类型"] == "反馈" and r["状态"] == "待复盘")
        return {"累计": counts, "触发复盘": sorted(k for k in counts if counts[k] > 5)}
    results = []
    for r in matches:
        title = (r["title"] + " " + r.get("标签", "")).casefold()
        body = bodies[r["ID"]].casefold()
        score = sum(3 if t.casefold() in title else int(t.casefold() in body)
                    for t in args.terms)
        if score:
            results.append((score, r["path"], r["title"], r["状态"]))
    return sorted(results, reverse=True)[:20]


if __name__ == "__main__":
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f"操作失败，请核对文件和权限。{error}")
