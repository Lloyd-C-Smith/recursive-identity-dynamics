"""Resource comparison for the mutable-codebook family. No self or learner."""
from array import array
from itertools import permutations, product
from math import factorial
from random import Random
from statistics import median
from time import perf_counter
import inspect
import json
import platform


def mutable(n, word):
    code = list(range(n))
    x = 0
    for t in word:
        op = code[t]
        if op < n-2:
            x ^= 1 << op
        elif op == n-2:
            code = [1-c if c < 2 else c for c in code]
        else:
            code = [(c+1) % n for c in code]
    return x, tuple(code)


def fixed(n, word):
    # Fixed arithmetic transition, no rewriting of the code itself.
    # The forward/inverse arrays store a permutation relative to a lazy offset.
    f = list(range(n))
    inv = list(range(n))
    off = x = 0
    for t in word:
        op = (f[t]+off) % n
        if op < n-2:
            x ^= 1 << op
        elif op == n-2:
            a, b = (-off) % n, (1-off) % n
            u, v = inv[a], inv[b]
            f[u], f[v] = b, a
            inv[a], inv[b] = v, u
        else:
            off = (off+1) % n
    return x, tuple((c+off) % n for c in f)


def build_table(n):
    codes = tuple(permutations(range(n)))
    idx = {p:i for i,p in enumerate(codes)}
    payloads = 1 << (n-2)
    transitions = array('I')
    for j, code in enumerate(codes):
        a = idx[tuple(1-c if c < 2 else c for c in code)]
        b = idx[tuple((c+1)%n for c in code)]
        for x in range(payloads):
            for c in code:
                transitions.append(j*payloads+(x^(1<<c)) if c<n-2 else
                                   (a if c==n-2 else b)*payloads+x)
    return codes, transitions


def table_run(n, word, codes, table):
    state = 0
    for t in word:
        state = table[n*state+t]
    i,x = divmod(state, 1<<(n-2))
    return x,codes[i]


def check_all_transitions(n,codes,table):
    # Check table via independent lazy-offset representation. Set offset 0.
    idx={c:i for i,c in enumerate(codes)}
    m=1<<(n-2)
    for j, code in enumerate(codes):
        for token in range(n):
            f=list(code); inv=[f.index(c) for c in range(n)]; off=0
            op=f[token]
            if op<n-2:
                delta=1<<op
            elif op==n-2:
                delta=0; u,v=inv[0],inv[1]; f[u],f[v]=1,0
            else:
                delta=0; off=1
            target=idx[tuple((c+off)%n for c in f)]
            for x in range(m):
                assert table[n*(j*m+x)+token]==target*m+(x^delta)
    return n*len(codes)*m


def stress_word(n, count, rng):
    """Generate 75%-in-expectation grammar-change inputs, outside timing."""
    code = list(range(n))
    word = []
    meta = 0
    for _ in range(count):
        op = rng.randrange(n-2,n) if rng.randrange(4) < 3 else rng.randrange(n-2)
        word.append(code.index(op))
        if op == n-2:
            code = [1-c if c < 2 else c for c in code]
            meta += 1
        elif op == n-1:
            code = [(c+1)%n for c in code]
            meta += 1
    return word, meta


def bits_needed(n):
    states=factorial(n) * (1<<(n-2))
    b=(states-1).bit_length()
    k=(n-1).bit_length()
    # Bit-packed model payload, not Python object size or universal code size.
    return states,b,n*k+n-2,(2*n+1)*k+n-2,(n*states*b+7)//8


def timed(fn, expected):
    times=[]
    for _ in range(5):
        t=perf_counter(); out=fn(); times.append(perf_counter()-t)
        assert out==expected
    return round(median(times)*1000,3)


def run():
    rng=Random(5609)
    results=[]
    total=0
    print('Python',platform.python_version(),platform.machine(),flush=True)
    print('Source bytes mutable/fixed/table builder+executor:',len(inspect.getsource(mutable).encode()),
          len(inspect.getsource(fixed).encode()),len((inspect.getsource(build_table)+inspect.getsource(table_run)).encode()),flush=True)
    for n in (4,5,6,7,8,16,32,64,128):
        states,b,mb,fb,packed=bits_needed(n)
        row=dict(n=n,states=str(states),minimum_bits=b,mutable_state_bits=mb,
                 fixed_state_bits=fb,packed_explicit_table_bytes=str(packed))
        # 100 independent sequences plus one 100k-token timing stream.
        for _ in range(100):
            word=[rng.randrange(n) for _ in range(1000)]
            assert mutable(n,word)==fixed(n,word)
        word=[rng.randrange(n) for _ in range(100000)]
        expected=mutable(n,word)
        row['mutable_ms']=timed(lambda:mutable(n,word),expected)
        row['fixed_ms']=timed(lambda:fixed(n,word),expected)
        stress, meta = stress_word(n,100000,rng)
        target=mutable(n,stress)
        row['stress_meta']=meta
        row['mutable_stress_ms']=timed(lambda:mutable(n,stress),target)
        row['fixed_stress_ms']=timed(lambda:fixed(n,stress),target)
        if n<=7:
            t=perf_counter(); codes,table=build_table(n)
            row['build_ms']=round(1000*(perf_counter()-t),3)
            row['table_bytes']=len(table)*table.itemsize
            row['checked_transitions']=check_all_transitions(n,codes,table)
            total+=row['checked_transitions']
            row['table_ms']=timed(lambda:table_run(n,word,codes,table),expected)
            row['table_stress_ms']=timed(lambda:table_run(n,stress,codes,table),target)
        results.append(row)
        print(json.dumps(row),flush=True)
    print('Total exact transition checks:',total,flush=True)
    print('900 independent 1000-token cross-size sequences agreed; all timing trials agreed.',flush=True)
    print('Neither compact implementation uses recursive calls.',flush=True)
    print('No grammar learning, selfhood, or consciousness is demonstrated.',flush=True)


if __name__=='__main__':
    run()
