# A useful relation hidden from single-link frequencies

The [relational transfer lab](../examples/relational_transfer_lab.py) reproduces the C49D question within C50. It uses an exact analytical reduction of a **different five-site rotor apparatus**. It runs independently of the C48 countercurrent gas.

```sh
python -m examples.relational_transfer_lab
python -m unittest tests.test_relational_transfer
```

Each site has a setting $s_i$ and a hidden local phase $g_i$ modulo three. A packet from $i$ to $j$ acquires a phase shift $g_j-g_i$. Write $y_i=s_i-g_i$ and $x_i=y_i-y_0$ for analysis. Subtracting the common rotation leaves 81 relative states. No site reads the hidden phases. At each contact the destination advances by $c+b[x_i=x_j]$ modulo three, for independent fair signs $b,c$. Changing payload $b$ affects the update exactly when the two relative phases agree.

After $0\to1$, each unused edge on the step-two pentagon has readiness $1/3$. The chance they are all ready rises from $1/81$ to $1/54$. Add $0\to3$ and ask whether $3\to1$ can receive. The two destinations independently have phase differences $(0,1,2)$ from the common source with probabilities $(1/2,1/4,1/4)$. Their agreement probability is $3/8$. Omitting either update or using only the independent middle kick gives $1/3$. Flipping the middle payload changes final readiness in one quarter of paired trials.

In the longer comparison every exposure samples an adjacent edge, direction and two signs. All $81\cdot40^{20}$ exposure histories retain their weights. The test visits each previously unused step-two edge once, covering $5!\,8^5$ ordered words by exact counting. The settings continue to evolve during testing.

| Exposures | First reception | All five | No reception |
|---:|---:|---:|---:|
| 0 | 33.333% | 0.450% | 13.137% |
| 20 | 34.352% | 0.984% | 13.215% |

The rise in the probability of receiving nothing rules out uniform improvement. A sign-blind rival holds the rotor half the time on agreement and otherwise applies the kick alone. The [tests](../tests/test_relational_transfer.py) verify that it reproduces every exposure transition after averaging the independent signs. A causal payload effect on particular trials can coexist with a statistical gain explained by fixed residence times.
