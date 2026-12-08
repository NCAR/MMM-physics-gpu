#!/usr/bin/env python3
"""Write GPU_SCHEME_STATUS.md: which MMM-physics schemes run on the GPU in MPAS-A and how
far each one is validated.

One row per scheme in tools/gpu_scheme_status.json, one column per MPAS-A physics suite
(mesoscale_reference, convection_permitting):
  🧪  (before the mark) a CPU unit test exists: tests/unit/test_<stem>.pf on the
      NCAR/MPAS-Model-CI ref given with --unit-test-ref
  ✅  ported and validated on the GPU: the scheme's files carry OpenACC directives at --ref,
      and an MPAS-A GPU ensemble consistency test (ECT) passed with an MMM-physics-gpu commit
      whose copy of those files is identical to --ref
  🔶  ported, not validated at --ref: OpenACC directives present, but no GPU ECT pass covers
      the current files (never tested, or the files changed after the last pass)
  ❌  not ported: no OpenACC directives (runs on the CPU)
  😀  (last) optimized on the CPU and the GPU ("optimized": true in the JSON)
  ²   validated in another suite only (the scheme is shared; this suite's case was not run)
  (blank) the scheme is not in that suite

Evidence comes from files only:
  * --ect-results: directories with the GPU harness's ect_<label>.RESULT files. A file counts
    when it has result=PASS, mode=gpu, and commit=<MMM-physics-gpu commit>. Its suite is the
    suite= value in the file, else --ect-suite (default mesoscale_reference).
  * "verified" entries in the JSON for validation done some other way.
The validation is an ECT (statistical consistency with a CPU ensemble), not bit-for-bit.

The details section lists, for each file, every subroutine and function with its count of
!$acc lines, so porting progress inside a scheme is visible. Routines whose names contain
init, final or table are one-time setup and are not counted.

Example (Derecho):
  tools/gpu_scheme_status.py \\
    --ect-results /glade/work/cmille73/gpu_port/mpas_gpu_mesoref_harness/results \\
    --unit-test-ref /glade/work/cmille73/MPAS-Model-CI:origin/unit-test-wsm6 \\
    --mpas-control /path/to/MPAS/src/core_atmosphere/physics/mpas_atmphys_control.F

Reads files and git objects only; it builds and runs nothing. Python 3.9 or newer.
"""

import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(REPO, "tools", "gpu_scheme_status.json")
OK, PART, NO, TEST, OPTIMIZED, OTHER = "✅", "🔶", "❌", "🧪", "😀", "²"
LABELS = {"mesoscale_reference": "mesoscale_reference", "convection_permitting": "convection_permitting"}
ONE_TIME = re.compile(r"init|final|table", re.I)

_ACC = re.compile(r"^\s*!\$acc\b", re.M | re.I)
_ACC_ROUTINE = re.compile(r"^\s*!\$acc\s+routine\b", re.M | re.I)
_PROC = re.compile(
    r"^[ \t]*(?:(?:pure|elemental|impure|recursive|module)[ \t]+)*"
    r"(?:(?:real|integer|logical|character|complex|double[ \t]+precision)(?:[ \t]*\([^)]*\))?[ \t]+)?"
    r"(subroutine|function)[ \t]+(\w+)", re.M | re.I)
_END = re.compile(r"^[ \t]*end[ \t]*(?:subroutine|function)\b", re.M | re.I)
_SUITE_IF = re.compile(r"config_physics_suite\s*\)\s*==\s*'(\w+)'", re.I)
_SUITE_SET = re.compile(r"(config_\w+_scheme)\s*=\s*'(\w+)'", re.I)


def git(repo, *args, check=True):
    result = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    if check and result.returncode != 0:
        sys.exit(f"git -C {repo} {' '.join(args)}: {result.stderr.strip()}")
    return result


def show(repo, ref, path):
    """File contents at ref, or None when the file does not exist there."""
    result = git(repo, "show", f"{ref}:{path}", check=False)
    return result.stdout if result.returncode == 0 else None


def short(repo, ref):
    return git(repo, "rev-parse", "--short", ref).stdout.strip()


def same_files(repo, commit, ref, files, reverts=None):
    """True when every file is identical at commit (or, for a file in reverts, at the commit
    it was taken from) and at ref."""
    reverts = reverts or {}
    return all(git(repo, "diff", "--quiet", reverts.get(f, commit), ref, "--", f,
                   check=False).returncode == 0 for f in files)


def routines(text):
    """[(kind, name, acc lines, has acc routine)] for each subroutine/function in text."""
    out = []
    for match in _PROC.finditer(text):
        end = _END.search(text, match.end())
        body = text[match.start(): end.start() if end else len(text)]
        out.append((match.group(1).lower(), match.group(2), len(_ACC.findall(body)),
                    bool(_ACC_ROUTINE.search(body))))
    return out


def suites_from_control(path, slots):
    """Suite -> scheme options, parsed from mpas_atmphys_control.F (the 'suite' defaults)."""
    suites, current = {}, None
    for line in open(path, errors="replace"):
        code = line.split("!", 1)[0]
        match = _SUITE_IF.search(code)
        if match:
            current = match.group(1)
            suites[current] = []
            continue
        if current and re.match(r"\s*(end\s*if|else)\b", code, re.I):
            current = None
        if current:
            for _var, value in _SUITE_SET.findall(code):
                if value not in suites[current]:
                    suites[current].append(value)
    return {s: v for s, v in suites.items() if s in slots}


def ect_passes(dirs, default_suite):
    """[(commit, suite, label, job, path, reverts)] for GPU ECT result files that passed.
    reverts maps a file to the commit the harness took it from instead (PHYS_REVERT lines)."""
    passes = []
    for directory in dirs:
        for path in sorted(glob.glob(os.path.join(directory, "ect_*.RESULT"))):
            fields, reverts = {}, {}
            for line in open(path, errors="replace"):
                revert = re.match(r"PHYS_REVERT applied:\s*(\w+):(\S+)", line)
                if revert:
                    reverts.update({f: revert.group(1) for f in revert.group(2).split("+")})
                    continue
                for key, value in re.findall(r"(\w+)=(\"[^\"]*\"|\S+)", line):
                    fields.setdefault(key, value.strip('"'))
            if fields.get("result") == "PASS" and fields.get("mode") == "gpu" and fields.get("commit"):
                passes.append((fields["commit"], fields.get("suite", default_suite),
                               fields.get("label", os.path.basename(path)),
                               fields.get("job", "").split(".")[0], path, reverts))
    return passes


def unit_tests(spec):
    """Stems of tests/unit/test_<stem>.pf at <repo>:<ref>."""
    if not spec:
        return set(), None
    repo, _, ref = spec.rpartition(":")
    names = git(repo, "ls-tree", "-r", "--name-only", ref, "--", "tests/unit").stdout.split()
    stems = {os.path.basename(n)[len("test_"):-len(".pf")] for n in names
             if os.path.basename(n).startswith("test_") and n.endswith(".pf")}
    return stems, f"{os.path.basename(repo.rstrip('/'))} `{ref}` ({short(repo, ref)})"


def main():
    global REPO
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ref", default="HEAD", help="MMM-physics-gpu ref to report on (default HEAD)")
    parser.add_argument("--ect-results", action="append", default=[],
                        help="directory with ect_<label>.RESULT files (repeatable)")
    parser.add_argument("--ect-suite", default="mesoscale_reference",
                        help="suite of result files without a suite= line (default %(default)s)")
    parser.add_argument("--unit-test-ref", help="<MPAS-Model-CI checkout>:<ref> holding tests/unit")
    parser.add_argument("--mpas-control", help="mpas_atmphys_control.F to read the suites from "
                                               "(default: the suites in the JSON)")
    parser.add_argument("--config", default=CONFIG, help="scheme table (default %(default)s)")
    parser.add_argument("-o", "--output", default=os.path.join(REPO, "GPU_SCHEME_STATUS.md"))
    parser.add_argument("--check", action="store_true",
                        help="do not write; exit 1 if --output differs from what would be written "
                             "(ignoring the date)")
    parser.add_argument("--repo", default=REPO,
                        help="MMM-physics-gpu checkout (default: the one holding this script)")
    args = parser.parse_args()
    REPO = args.repo

    config = json.load(open(args.config))
    suites = config["suites"]
    if args.mpas_control:
        parsed = suites_from_control(args.mpas_control, suites)
        for suite, options in parsed.items():
            if sorted(options) != sorted(suites[suite]):
                print(f"warning: {suite} in {args.mpas_control} differs from the JSON; using the file",
                      file=sys.stderr)
            suites[suite] = options
    ref = short(REPO, args.ref)
    schemes = config["schemes"]

    # Files in the repo that no scheme or library claims: a new scheme needs a JSON entry.
    tracked = [f for f in git(REPO, "ls-tree", "--name-only", args.ref).stdout.split()
               if f.endswith((".F90", ".F"))]
    claimed = {f for s in schemes for f in s["files"]} | set(config.get("libraries", []))
    for path in sorted(set(tracked) - claimed):
        print(f"warning: {path} belongs to no scheme in {args.config}", file=sys.stderr)

    passes = ect_passes(args.ect_results, args.ect_suite)
    # Newest first (commit time, then result file time), so each row shows its latest validation.
    def age(p):
        stamp = git(REPO, "log", "-1", "--format=%ct", p[0], check=False).stdout.strip() or "0"
        return (int(stamp), os.path.getmtime(p[4]))
    passes_newest_first = sorted(passes, key=age, reverse=True)
    used = set()
    stems, unit_source = unit_tests(args.unit_test_ref)

    rows, details, counts = [], [], {s: [0, 0] for s in suites}
    for scheme in schemes:
        name, files = scheme["name"], scheme["files"]
        texts = {f: show(REPO, args.ref, f) for f in files}
        missing = [f for f, t in texts.items() if t is None]
        if missing:
            sys.exit(f"{name}: {', '.join(missing)} not in {args.ref}")
        acc = sum(len(_ACC.findall(t)) for t in texts.values())

        # Validation: a passing GPU ECT whose commit has these files identical to ref.
        valid_suites, latest, stale = set(), None, None
        for commit, suite, label, job, _path, reverts in passes_newest_first:
            if git(REPO, "cat-file", "-e", commit + "^{commit}", check=False).returncode != 0:
                print(f"warning: {label}: commit {commit[:9]} not in this repository", file=sys.stderr)
                continue
            tested_acc = sum(len(_ACC.findall(show(REPO, reverts.get(f, commit), f) or ""))
                             for f in files)
            if not tested_acc:
                continue
            if same_files(REPO, commit, args.ref, files, reverts):
                valid_suites.add(suite)
                used.add((label, job, commit[:7], suite))
                latest = latest or (commit[:7], label, job, suite)
            else:
                stale = stale or (commit[:7], label, job, suite)
        for entry in config.get("verified", []):
            if entry["scheme"] == name and same_files(REPO, entry["commit"], args.ref, files):
                valid_suites.add(entry.get("suite", args.ect_suite))
                latest = latest or (entry["commit"][:7], entry.get("evidence", "see JSON"), "",
                                    entry.get("suite", args.ect_suite))

        if not acc:
            mark = NO
        elif valid_suites:
            mark = OK
        else:
            mark = PART
        cells = []
        for suite, options in suites.items():
            if name not in options:
                cells.append("")
                continue
            cell = (f"{TEST} " if scheme.get("unit_test") in stems else "") + mark
            if mark == OK and suite not in valid_suites:
                cell += OTHER
            if scheme.get("optimized"):
                cell += f" {OPTIMIZED}"
            cells.append(cell)
            counts[suite][0 if mark == OK else 1] += 1
        if latest:
            evidence = f"GPU ECT {latest[1]}" + (f" (job {latest[2]})" if latest[2] else "") + \
                       f", commit `{latest[0]}`, {latest[3]}"
        elif stale and acc:
            evidence = f"no GPU ECT with these files (newest pass: {stale[1]}, job {stale[2]}, `{stale[0]}`)"
        else:
            evidence = "no GPU ECT yet" if acc else ""
        rows.append(f"| `{name}` | {scheme.get('slot', '')} | " + " | ".join(cells) +
                    f" | {acc} | {evidence} |")

        # Details: per file, per routine.
        lines = [f"### `{name}`", ""]
        if scheme.get("notes"):
            lines += [scheme["notes"], ""]
        for path, text in texts.items():
            procs = routines(text)
            step = [p for p in procs if not ONE_TIME.search(p[1])]
            done = [p for p in step if p[2]]
            lines += [f"<details><summary><code>{path}</code>: {len(_ACC.findall(text))} <code>!$acc</code> lines; "
                      f"{len(done)}/{len(step)} per-step routines with OpenACC</summary>", "",
                      "| Routine | Kind | `!$acc` lines | `acc routine` |", "|---|---|--:|:-:|"]
            for kind, proc, n, is_routine in procs:
                tag = " (one-time)" if ONE_TIME.search(proc) else ""
                lines.append(f"| `{proc}`{tag} | {kind} | {n} | {'yes' if is_routine else ''} |")
            lines += ["", "</details>", ""]
        details += lines

    header = " | ".join(f"**{counts[s][0]}/{sum(counts[s])}**" for s in suites)
    evidence_list = "\n".join(f"- {label}: job {job}, MMM-physics-gpu `{commit}`, {suite}"
                               for label, job, commit, suite in sorted(used)) or "none"
    today = datetime.date.today().isoformat()
    text = f"""# GPU status of the MMM-physics schemes in MPAS-A

Which MMM-physics schemes run on the GPU (OpenACC, CUDA managed memory) when MPAS-A uses them,
by MPAS-A physics suite, and how far each is validated. Schemes in MPAS-A itself (RRTMG,
cld_fraction, Noah, Thompson, Grell-Freitas) are tracked in NCAR/MPAS-Model-CI.

- {TEST} a CPU unit test exists (pFUnit, NCAR/MPAS-Model-CI `tests/unit`)
- {OK} ported and validated on the GPU: an MPAS-A GPU ensemble consistency test (ECT) passed
  with these exact files
- {PART} ported (OpenACC directives present), not validated with the current files
- {NO} not ported: runs on the CPU
- {OPTIMIZED} optimized on the CPU and the GPU
- {OTHER} validated in another suite only (shared scheme)
- blank: not in that suite

Generated {today} by `tools/gpu_scheme_status.py` for `{args.ref}` (`{ref}`).
GPU ECT passes read: {len(passes)}, of which {len(used)} cover the current files of at least one
scheme (listed at the end). The table shows the newest one per scheme.
Unit tests read from: {unit_source or "not given"}.
ECT checks statistical consistency with a CPU ensemble; it is not a bit-for-bit test.

| Scheme | Slot | {" | ".join(LABELS.get(s, s) for s in suites)} | `!$acc` lines | Last GPU validation |
|---|---|{"|".join([":-:"] * len(suites))}|--:|---|
| **{OK} / schemes in suite** | | {header} | | |
""" + "\n".join(rows) + """

## Details by scheme

Per file: every subroutine and function and its `!$acc` line count. One-time setup routines
(names with init, final or table) are listed but not counted. A routine with 0 lines may still
run on the GPU when it is inlined or called from a ported loop; check `-Minfo=accel`.

""" + "\n".join(details) + f"""
## GPU ECT passes that cover the current files

{evidence_list}
"""

    if args.check:
        old = open(args.output).read() if os.path.isfile(args.output) else ""
        strip = lambda s: re.sub(r"Generated \d{4}-\d{2}-\d{2}", "Generated", s)
        if strip(old) != strip(text):
            print(f"{args.output} is out of date; rerun tools/gpu_scheme_status.py", file=sys.stderr)
            return 1
        return 0
    with open(args.output, "w") as out:
        out.write(text)
    print(f"{args.output}: " + ", ".join(f"{s} {counts[s][0]}/{sum(counts[s])}" for s in suites))
    return 0


if __name__ == "__main__":
    sys.exit(main())
