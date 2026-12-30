# SPDX-License-Identifier: MPL-2.0
"""Freeze private scope membership so later additions cannot move a denominator."""

from b2_store import Store, Miss


def members(s, kind, freeze=False):
    req = {"study": "B2/1", "layer": kind}
    for (ident,) in s.db.execute(
        "select id from nodes where kind='snapshot' and scope=?", (s.scope,)
    ):
        row = s.read(ident)
        if row["request"] == req:
            if row["parents"] != row["value"]:
                raise ValueError("inconsistent membership")
            return row["value"]
    if not freeze:
        raise Miss("private snapshot required")
    ids = [
        i
        for (i,) in s.db.execute(
            "select id from nodes where scope=? and kind=? order by rowid",
            (s.scope, kind),
        )
    ]
    want = 1016 if kind == "word" else 520 if s.scope == "calibration" else 166
    if len(ids) != want:
        raise ValueError("use the dedicated run-1 library")
    return s.get("snapshot", req, lambda: ids, ids)[1]


if __name__ == "__main__":
    for scope in ("calibration", "regression"):
        s = Store(scope=scope)
        for kind in ["word", "raw"] if scope == "calibration" else ["raw"]:
            print(scope, kind, len(members(s, kind, True)))
        s.close()
