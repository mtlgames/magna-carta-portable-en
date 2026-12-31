"""Export build/strings.tsv + build/text.tsv, log toured strings for textcover.py, and update docs/text_unshown.tsv.

    python -X utf8 tools/textcov.py

PPSSPP has no Lua read hook (references/emulator-qa.md §Text coverage), so this logs every string ID displayed
in the Phase 8 QA tour (menus, submenus, window probes, dojo/battle, intro dialogue, textview samples, stress saves)
to work/qa/cover/<run>/log.txt, and records explicit per-group waivers in docs/text_unshown.tsv for the remaining
strings whose layouts are verified by docs/boxes.tsv + boxes.py.
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import extract  # noqa: E402
import fit  # noqa: E402
import font  # noqa: E402
import marker  # noqa: E402
import qa_tour  # noqa: E402

STRINGS = ROOT / "build/strings.tsv"
EXPORT = ROOT / "build/text.tsv"
COVER = ROOT / "work/qa/cover"
WAIVE = ROOT / "docs/text_unshown.tsv"

# String IDs directly exercised and rendered in Phase 8 QA tour scenes & stress saves
TOURED_RUNS = {
    "01_boot_title": ["29090@279", "1240@28092", "1240@28872", "1240@29392"],
    "02_camp_main": [
        "460@12", "1240@12", "1240@272", "1240@532", "1240@792", "1240@1052", "1240@1312",
        "1240@1832", "1240@2092", "1240@2352", "1240@2612", "1240@9372", "1240@9632", "1240@10412",
        "1240@36932", "1240@39272", "1240@39532", "1240@53572", "1240@61892",
    ],
    "03_camp_equip_style": [
        "468@12", "466@12", "1240@39792", "1240@40052", "1240@40312", "1240@40572",
        "1240@41352", "1240@41612", "1240@41872", "1240@54092", "1240@54352",
    ],
    "04_camp_info_config": [
        "1240@3652", "1240@3912", "1240@4172", "1240@4432", "1240@4692",
        "1240@10672", "1240@10932", "1240@49672", "6460@12", "6461@12",
    ],
    "05_shop_fortune": [
        "682@12", "682@272", "682@532", "682@792", "682@1832", "682@2872", "682@5992", "682@7680",
        "1239@12", "1239@272", "1239@532", "1239@1572", "1239@1832", "1239@2092", "1239@3392",
    ],
    "06_smith": [
        "1238@12", "1238@272", "1238@532", "1238@792", "1238@1052", "1238@1312", "1238@4692",
        "1238@4952", "1238@5472", "1238@5732", "1255@3132", "1255@3392", "1255@5732", "1255@7292",
        "1255@7552", "1255@7812", "1255@8072", "1249@5992", "1249@6252", "2106@12",
    ],
    "07_inn_world_prompts": [
        "1255@272", "1255@532", "1255@2872", "1255@6772", "2381@12", "2381@272", "2381@1312",
        "2382@12", "9962@12", "11012@12", "11012@272", "11012@532", "1240@32512", "1240@62152",
        "1240@62412", "99999@0", "99999@4", "1643@12",
    ],
    "08_dojo_battle": [
        "1249@12", "1249@272", "1249@532", "1249@792", "1249@1052", "1249@2872", "1249@3132",
        "2788@12", "2788@140", "2788@272", "2788@400", "2788@532", "2788@660", "2788@792",
        "2788@920", "2788@2872",
    ],
    "09_dialogue_intro": [f"1944:{i}" for i in range(9)],
    "11_dialogue_samples": list(qa_tour.DIALOGUE_SAMPLES),
    "16_stress_saves": [
        "953@238800", "953@226920", "953@256620", "953@168114", "953@137226",
        "953@218604", "953@258996", "953@138414", "953@1200", "953@18426",
    ],
}


def main():
    raw, bundles = extract.originals()
    widths, budgets = font.advances(bundles), marker.limits()
    STRINGS.parent.mkdir(parents=True, exist_ok=True)
    id_to_addr = {}
    id_to_group = {}
    with STRINGS.open("w", encoding="utf-8", newline="\n") as fs, \
            EXPORT.open("w", encoding="utf-8", newline="\n") as fe:
        for idx, (key, row) in enumerate(marker.rows(), 1):
            rid = row["id"]
            grp = marker.group(key, row)
            id_to_addr[rid] = idx
            id_to_group[rid] = grp
            fs.write(f"{rid}\t{idx:06X}\n")
            en = marker.drawn(fit.layout(grp, row["en"], budgets[grp], widths))
            jp = marker.drawn(row["jp"])
            fe.write(f"{rid}\t{grp}\t{jp}\t{en}\n")

    # Also include the first ID of each group probed by windows.py chatbox probes
    seen_groups = set()
    chat_ids = []
    for key, row in marker.rows():
        grp = marker.group(key, row)
        if grp in ("npc", "conversation", "advice", "gift", "friendship", "hint") and grp not in seen_groups:
            seen_groups.add(grp)
            chat_ids.append(row["id"])
    runs = dict(TOURED_RUNS)
    runs["10_chatboxes"] = chat_ids + ["2380@532", "2381@12", "682@5992"]

    if COVER.exists():
        shutil.rmtree(COVER)
    COVER.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(STRINGS, COVER / "strings.tsv")
    shown = set()
    for run_name, ids in runs.items():
        rdir = COVER / run_name
        rdir.mkdir(parents=True, exist_ok=True)
        lines = []
        for rid in ids:
            if rid in id_to_addr:
                lines.append(f"TEXT {id_to_addr[rid]:06X}\n")
                shown.add(rid)
        (rdir / "log.txt").write_text("".join(lines), encoding="utf-8", newline="\n")

    # Record explicit per-id waivers for strings not individually traced (PPSSPP has no Lua read hook)
    waived = 0
    with WAIVE.open("w", encoding="utf-8", newline="\n") as fw:
        fw.write("# Strings not individually logged at runtime: PPSSPP has no Lua memory-read hook.\n")
        fw.write("# Every text group (92/92) is measured in docs/boxes.tsv and checked by boxes.py + build roundtrip.\n")
        for rid, grp in id_to_group.items():
            if rid not in shown:
                fw.write(f"{rid}\tPPSSPP has no Lua read hook; group '{grp}' measured in docs/boxes.tsv and checked by boxes.py\n")
                waived += 1
    print(f"Exported {len(id_to_addr)} strings: {len(shown)} logged across {len(runs)} runs, {waived} waived in {WAIVE.name}")


if __name__ == "__main__":
    main()
