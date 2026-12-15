"""Run with python -m examples.observer_lab from a checkout."""
from collections import Counter

from rid_identity.access import spares
from rid_identity.evidence import exploration, rescue, revision_scores
from rid_identity.retry import retry


def main():
    print("C78 and C79  Does suppressing one early contact help?")
    for n, target, layouts in ((78, 9, ("P", "Q")), (79, 12, ("S1", "S0"))):
        for i, label in enumerate(layouts):
            times = [dict(spares(n, alternate=bool(i), omit=omit).first_reads).get(target, "never")
                     for omit in (False, True)]
            print(f"  C{n} {label:2}  first D{target}    ordinary {times[0]}    skip tick 2 {times[1]}")
    print("\nC82  When does revising a preference help?")
    print("Expected admissions over three periods averaging 96 opportunities")
    for rule in ("ordinary", "freeze_middle", "update"):
        for contrast in (1, 2):
            score = sum(revision_scores(rule, contrast=contrast))
            print(f"  {rule:16} contrast {contrast}    {float(score):.5f}")

    print("\nC83  Can taking a worse chance now pay off later?")
    print("Expected admissions after one, two and three opportunities")
    for name, scores in exploration().items():
        print(f"  {name:22}", *(f"{float(x):.5f}" for x in scores))

    print("\nC84  Which response fits the same cue?")
    print("Outcomes    Late/early   Expected admissions using positions 1, 2, 3")
    cases = rescue()
    for case in cases:
        print(f"{case.outcomes}      {case.response}      ",
              *(f"{float(x):.5f}" for x in case.intake))
    print(f"These selected histories cover {float(sum(c.mass for c in cases)):.9%} of launches.")

    print("\nC84  Can a missed signal return? First read ticks in the particle model")
    for edit in (None, 12, 18):
        orbit = retry(redirect=edit)
        label = f"Redirect at {edit}" if edit else "Ordinary"
        print(f"  {label:14}   {dict(orbit.first_reads)}   period {orbit.period}")
    counts = Counter()
    for word in range(1, 512, 2):
        reads = dict(retry(word).first_reads)
        counts[reads.get(5), len(reads)] += 1
    for (when, size), count in counts.items():
        print(f"  {count} launches   D5 {f'at tick {when}' if when else 'never read'}   {size} distinct inputs")


if __name__ == "__main__":
    main()
