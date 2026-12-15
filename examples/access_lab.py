"""Run with python -m examples.access_lab from a checkout."""
from rid_identity.access import access_bounds, recovery, replay, turn


def main():
    for n in range(57, 85):
        print(f"C{n}  {len(replay(n))} matched collisions in 96 ticks")
    print("C71 first reads by address", recovery(), "one omission", recovery(delays=1))
    for history in ("A", "B"):
        print(history, "left and right read ticks", *(turn(history, d).reads for d in (-1, 1)))
    for objective in ("mean", "any", "three"):
        print(objective, {k: round(float(v), 5) for k, v in access_bounds(objective).items()})


if __name__ == "__main__":
    main()
