"""The English of script/ as rebuilt text tables for build.build(). Rows without English keep the Japanese."""
import extract
import fit
import font
import marker
import textbank


def tables():
    raw, bundles = extract.originals()
    widths, budgets = font.advances(bundles), marker.limits()
    values, keys = {}, set()
    for key, row in marker.rows():
        if row["en"]:
            group = marker.group(key, row)
            values[row["id"]] = fit.layout(group, row["en"], budgets[group], widths).encode("cp932")
            keys.add(key)
    print(f"{len(values)} English rows in {len(keys)} tables", flush=True)
    # The build wants every table that has physical copies in the bundles, edited or not.
    keys |= textbank.CELF_ONLY | textbank.CELF_SHARED | {textbank.MAP_BUTTONS}
    return {key: textbank.rebuild(key, raw[key], values) for key in keys}
