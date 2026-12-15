"""Small exact GF(2) helpers. Matrices are tuples of integer row masks."""


def masks(values, width):
    if type(width) is not int or width < 0:
        raise ValueError('width must be a nonnegative integer')
    values = tuple(values)
    if any(type(v) is not int or not 0 <= v < (1 << width) for v in values):
        raise ValueError('mask outside declared width')
    return values


def rank(rows):
    basis = {}
    for row in rows:
        if type(row) is not int or row < 0:
            raise ValueError('rows must be nonnegative integer masks')
        while row:
            pivot = row.bit_length() - 1
            if pivot not in basis:
                basis[pivot] = row
                break
            row ^= basis[pivot]
    return len(basis)


def apply(rows, x):
    return sum(((r & x).bit_count() % 2) << i for i, r in enumerate(rows))


def compose(left, right):
    right = tuple(right)
    left = masks(left, len(right))
    return tuple(_row_product(r, right) for r in left)


def _row_product(row, right):
    out = 0
    for i, r in enumerate(right):
        if row & (1 << i):
            out ^= r
    return out


def identity(n):
    return tuple(1 << i for i in range(n))


def inverse(rows):
    rows = tuple(rows)
    n = len(rows)
    work = [r | (1 << (n+i)) for i, r in enumerate(masks(rows, n))]
    for i in range(n):
        j = next((j for j in range(i, n) if work[j] & (1 << i)), None)
        if j is None:
            raise ValueError('matrix is singular')
        work[i], work[j] = work[j], work[i]
        for j in range(n):
            if j != i and work[j] & (1 << i):
                work[j] ^= work[i]
    return tuple(r >> n for r in work)
