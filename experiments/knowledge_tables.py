"""Independent arithmetic checks and compact release measurements for M3.7."""
from statistics import mean, median

from knowledge import KNOWLEDGE, evaluate, latest


def sample(seed, i, channel):
    """Independent Python evaluation of the shared workload draw."""
    mask = (1 << 64) - 1
    v = (seed + 0x9e3779b97f4a7c15*(1 + 64*i + channel)) & mask
    v = ((v ^ (v >> 30))*0xbf58476d1ce4e5b9) & mask
    v = ((v ^ (v >> 27))*0x94d049bb133111eb) & mask
    return (v ^ (v >> 31)) >> 32


def expected(seed, x, depth, damage=False):
    for j in range(depth):
        a = 1 + sample(seed, j, 0) % 4
        if damage and not j:
            a = a % 4 + 1
        x = a*(x % 16) + sample(seed, j, 1) % 100
    return x


def audit_chain(data):
    lines = []
    for record in data:
        seed, rows = record["seed"], record["rows"]
        full, altered = [], []
        for g in range(6):
            depth = 2*g+2
            full.append(len({expected(seed, x, depth) for x in range(16)}))
            altered.append(sum(expected(seed, x, depth) != expected(seed, x, depth, True)
                               for x in range(16)))
            probes = [8+sample(seed, 1000+32*g+t, 3) % 8 for t in range(32)]
            correct = sum(expected(seed, x, depth) == expected(seed, x, depth, g >= 3)
                          for x in probes)
            assert rows["damaged"]["cells"][g][1] == correct
            assert rows["inherit"]["cells"][g][:2] == [depth, 32]
        lines.append([seed, full, altered])
    print("Post-run diagnostic over all 16 inputs. Altered counts hypothetically change the first coefficient at every depth. Registered damage starts at depth eight.\n")
    table(["Seed", "Distinct outputs by depth", "Changed outputs by depth"], lines)


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|"*len(head))
    for row in rows:
        print("| " + " | ".join(str(round(x, 3)) if isinstance(x, float)
                                 else str(x) for x in row) + " |")
    print()


def measurements(i, stage):
    run, report = latest(stage)
    data = report["data"]
    passed, failed, metrics = evaluate(stage, data)
    decision = "reject" if failed else "accept" if passed else "inconclusive"
    assert metrics == report["metrics"] and decision == report["verdict"]
    rows = [d["rows"] for d in data]
    print(f"## {stage.upper()} | {decision}\n")
    print(f"[Protocol]({stage}-protocol.md) and [review]({stage}-review.md). Run {run}. "
          f"Seeds {data[0]['seed']} through {data[-1]['seed']}.\n")
    for control, stats in metrics["paired"].items():
        print(f"Paired savings for {metrics['candidate']} against {control} {stats['savings']}. "
              f"Mean {stats['mean']}, summed excess wrong {stats['excess']}.\n")

    def bill(k):
        arms = [r[k] for r in rows]
        return [k, mean(a["loss"] for a in arms)] + [
            mean(a["bill"][f] for a in arms)
            for f in ("correct", "refused", "wrong", "obs", "fit", "work", "planning",
                      "storage", "maintenance", "validation", "bytes", "transport")
        ] + [median(a["ns"] for a in arms)/1000]

    table("Arm Loss Correct Refused Wrong Obs Fit Work Plan Storage Maintain Verify Bytes Transport us".split(),
          [bill(k) for k in rows[0]])

    if i == 0:
        def economics(k):
            cells = rows[0][k]["cells"]
            return [k]+[sum(c[6] for c in cells if c[0] == public and c[4] == price)
                        for public in (False, True) for price in (1, 12)] + [
                            median(c[7] for c in cells)]
        table(["Arm", "Empirical low", "Empirical high", "Public low", "Public high",
               "First answer median ticks"], [economics(k) for k in rows[0]])
        for r in rows:
            for a, b, c in zip(*(r[k]["cells"] for k in ("retain","compact","predict"))):
                public, bands, n, _, price, refresh = a[:6]
                diff = (2*n+1+32*n*public-2*price-2)*bands*(1+refresh)
                assert a[6]-b[6] == diff and c[6] == min(a[6], b[6])
    if i == 1:
        table(["Arm","Same","Disjoint","Partial","Conflict","Private"],
              [[k]+[c[2] for c in r["cells"]] for k,r in rows[0].items()])
    if i == 3:
        table(["Arm","None","None reversed","Half","Half reversed","Full","Full reversed"],
              [[k]+[c[2] for c in r["cells"]] for k,r in rows[0].items()])
    if i == 4:
        for d in data:
            s = d["seed"]
            x = [8+sample(s, 1000+j, 3)%8 for j in range(128)]
            outputs = [expected(s, v, 2) for v in x]
            assert all(0 <= v < 160 for v in outputs)
            reverse = [expected(s, (1+sample(s,1,0)%4)*v+sample(s,1,1)%100, 1) for v in x]
            assert sum(a == b for a,b in zip(outputs,reverse)) == d["rows"]["reversed"]["bill"]["correct"]
    if i == 5:
        table(["Arm","G1","G2","G3","G4","G5","G6"],
              [[k]+[str(c[0])+"/"+str(c[1]) for c in r["cells"]] for k,r in rows[0].items()])
        audit_chain(data)
    if 6 <= i <= 9:
        records = []
        for k in rows[0]:
            for group in zip(*(r[k]["cells"] for r in rows)):
                a = group[0]
                keys = ["loss", "correct", "bytes", "remote", "copies", "rebuilt"]
                records.append([k,a["hazard"],a["price"]]+[mean(c[m] for c in group) for m in keys]+[
                    mean(c["immediate"] for c in group), mean(c["phases"][-1][2] for c in group)])
        table("Arm Scenario Price Loss Correct Bytes Remote Copies Rebuilt Immediate Final".split(), records)
    if i == 10:
        for j, label in enumerate(["Loss","Success","Local distinct keys"]):
            table([label]+[str(t) for t in range(1,15)],[[k]+[
                mean(r[k]["cells"][0]["phases"][t][j] for r in rows)
                for t in range(14)] for k in rows[0]])
    if i == 11:
        for d in data:
            expected_zero = sum(sample(d["seed"],j,7)%16 == 0 for j in range(48))
            assert d["rows"]["edges"]["cells"]["cut"] == expected_zero
            assert d["rows"]["reset"]["cells"]["zero"] == expected_zero
        table(["Arm","Step 1","Step 2","Step 3","After edge cut"], [[k]+[
            str(c[0])+"/"+str(c[1]) for c in rows[0][k]["cells"]["phases"]]+[
                mean(r[k]["cells"]["cut"] for r in rows)] for k in rows[0]])
    if i == 12:
        table(["Arm","Live","Independent","0 labels","4 labels","48 labels"],[
            [k,c["initial"],c["independent"]]+c["repaired"] for k,arm in rows[0].items()
            for c in [arm["cells"]]])


if __name__ == "__main__":
    for index, name in enumerate(KNOWLEDGE):
        measurements(index, name)
