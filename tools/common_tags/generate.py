"""Build NetEase item and block tags from the pinned, offline NeoForge snapshot."""

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from .mapping import extra_group_members, map_member


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUTPUT = ROOT / "behavior_packs/industrial_mod_lib/netease_tags"
REPORT = ROOT / "docs/common-tags-coverage.json"
INDEX = ROOT / "docs/common-tags-index.md"


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def compile_registry(registry, tags, resolve_member):
    """Keep public child tags live. Inline pinned Java-only dependency tags."""
    visiting = []
    records = {}

    @lru_cache(maxsize=None)
    def visit(name):
        if name in visiting:
            raise ValueError("Tag cycle: " + " -> ".join(visiting + [name]))
        visiting.append(name)
        entries = []
        effective = set()
        java_ids = set()
        unresolved = set()
        skipped = {}
        optional = []
        affected = []
        for value in tags[name]:
            member = value if isinstance(value, str) else value["id"]
            required = isinstance(value, str) or value.get("required", True)
            if member.startswith("#"):
                child = member[1:]
                if child not in tags:
                    if required:
                        raise ValueError("%s %s requires missing %s" % (registry, name, member))
                    optional.append(member)
                    continue
                child_entries, child_members, child_java, child_missing = visit(child)
                if child.startswith("c:"):
                    entries.append(member)
                else:
                    entries.extend(child_entries)
                effective.update(child_members)
                java_ids.update(child_java)
                unresolved.update(child_missing)
                if child_missing:
                    affected.append(child)
            else:
                java_ids.add(member)
                mapped, reason = resolve_member(registry, member)
                if reason:
                    skipped[member] = reason
                    unresolved.add(member)
                if not mapped and not reason:
                    raise ValueError("Missing mapping reason for " + member)
                entries.extend(mapped)
                effective.update(mapped)
        # A shared Bedrock identifier can represent a full Java variant family
        # even when its individual variants cannot be tagged independently.
        extra, covered = extra_group_members(registry, java_ids)
        entries.extend(set(extra) - effective)
        effective.update(extra)
        unresolved.difference_update(covered)
        visiting.pop()
        if unresolved:
            status = "partial" if effective else "unmapped"
        else:
            status = "mapped" if effective else "empty"
        records[name] = dict(status=status, members=len(effective))
        missing_here = {k: v for k, v in skipped.items() if k in unresolved}
        if missing_here:
            records[name]["mapping_notes"] = missing_here
        if covered:
            records[name]["covered_as_group"] = sorted(covered)
        if affected and unresolved:
            records[name]["affected_children"] = sorted(set(affected))
        if optional:
            records[name]["absent_optional_references"] = sorted(set(optional))
        return tuple(sorted(set(entries))), frozenset(effective), java_ids, unresolved

    output = {}
    for name in sorted(tags):
        if name.startswith("c:"):
            entries, _, _, _ = visit(name)
            # One flat file per tag, including empty public extension points.
            filename = registry + "__" + name[2:].replace("/", "__") + ".json"
            if filename in output:
                raise ValueError("Filename collision: " + filename)
            output[filename] = dict(type=registry, identifier=name, items=entries)
    return output, dict(sorted(records.items()))


def render_index(definitions_by_registry, coverage):
    registry_titles = {"item": "物品标签", "block": "方块标签"}
    status_titles = {"mapped": "完整映射", "partial": "部分映射",
                     "empty": "默认空标签", "unmapped": "无可映射成员"}
    lines = [
        "# IML 公共标签索引",
        "",
        "由标签生成器自动更新。标签链接指向行为包实际加载的 JSON。",
        "成员数按默认配置展开子标签后去重统计。其他模组可以追加成员。",
        "映射差异与可选引用见[逐项覆盖报告](common-tags-coverage.json)。",
    ]
    output_dir = OUTPUT.relative_to(ROOT).as_posix()
    for registry, title in registry_titles.items():
        definitions = definitions_by_registry[registry]
        rows = sorted((definition["identifier"], filename)
                      for filename, definition in definitions.items())
        families = {identifier.split("/", 1)[0] for identifier, _ in rows if "/" in identifier}
        groups = defaultdict(list)
        for identifier, filename in rows:
            family = identifier.split("/", 1)[0]
            groups[family if family in families else ""].append((identifier, filename))
        lines.extend(("", f"## {title}（{len(rows)}）"))
        for family, entries in sorted(groups.items()):
            heading = f"`{family}`" if family else "独立标签"
            lines.extend(("", f"### {heading}", "",
                          "| 标签 | 默认成员数 | 状态 |", "| --- | ---: | --- |"))
            for identifier, filename in entries:
                detail = coverage[registry]["tags"][identifier]
                target = f"../{output_dir}/{filename}"
                status = status_titles[detail["status"]]
                lines.append(f"| [`{identifier}`]({target}) | {detail['members']} | {status} |")
    return ("\n".join(lines) + "\n").encode("utf-8")


def generate(check):
    snapshot = json.loads((HERE / "upstream.json").read_bytes())
    files = {}
    coverage = {}
    definitions_by_registry = {}
    for registry in ("block", "item"):
        definitions, details = compile_registry(registry, snapshot["tags"][registry], map_member)
        definitions_by_registry[registry] = definitions
        for filename, definition in definitions.items():
            files[OUTPUT / filename] = json_bytes(definition)
        counts = Counter(v["status"] for k, v in details.items() if k.startswith("c:"))
        coverage[registry] = {"summary": dict(sorted(counts.items())), "tags": details}
        print(registry, len(definitions), dict(counts))
    files[REPORT] = json_bytes(coverage)
    files[INDEX] = render_index(definitions_by_registry, coverage)
    stale = sorted(p for registry in coverage for p in OUTPUT.glob(registry + "__*.json")
                   if p not in files)
    changed = [p for p, content in files.items() if not p.exists() or p.read_bytes() != content]
    if check:
        if changed or stale:
            raise SystemExit("Generated output differs:\n" + "\n".join(map(str, changed + stale)))
        return
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for p in changed:
        p.write_bytes(files[p])
    for p in stale:
        p.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify committed outputs without writing")
    generate(parser.parse_args().check)
