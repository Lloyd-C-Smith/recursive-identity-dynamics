import unittest
from itertools import combinations, permutations
from examples.anonymous_roles_lab import (FRUCHT, adjacency, refinement, raw_terms,
    flat_terms, equality_signature, automorphism_orbits, rewiring_control,
    tag_exchange, connected, scan)


class AnonymousRoleTests(unittest.TestCase):
    def test_all_connected_five_vertex_graphs(self):
        result=scan(5)
        self.assertEqual((result['graphs'],result['degree_pairs'],result['refined_pairs'],
                          result['global_pairs'],result['encoding_controls']),
                         (728,4960,5800,5800,728))

    def test_global_comparator_against_unpruned_permutations(self):
        pairs=tuple(combinations(range(4),2))
        for mask in range(1<<len(pairs)):
            edges={e for i,e in enumerate(pairs) if mask>>i&1}
            adj=adjacency(4,edges)
            valid=[p for p in permutations(range(4))
                   if {tuple(sorted((p[a],p[b]))) for a,b in edges}==edges]
            orbits, count=automorphism_orbits(adj)
            self.assertEqual(count,len(valid))
            self.assertEqual(orbits,tuple(tuple(sorted({p[i] for p in valid})) for i in range(4)))

    def test_asymmetric_regular_graph_remains_locally_indistinguishable(self):
        adj=adjacency(12,FRUCHT)
        self.assertTrue(connected(adj))
        self.assertEqual({len(row) for row in adj},{3})
        self.assertEqual(automorphism_orbits(adj), (tuple((i,) for i in range(12)),1))
        self.assertTrue(all(len(set(c))==1 for c in refinement(adj,64)))

    def test_rewiring_changes_role_not_memory_record(self):
        _, role, memory=rewiring_control()
        self.assertEqual(role,(1,0,2,3,4,5))
        self.assertEqual(memory,tuple(range(6)))

    def test_independent_tags_reconstruct_or_abstain(self):
        adj=adjacency(12,FRUCHT)
        tags=tuple(reversed(range(12)))
        for i,report in enumerate(tag_exchange(adj,tags)):
            graph,root,orbit=report
            self.assertEqual(root,tags[i])
            self.assertEqual(orbit,(root,))
            self.assertEqual(set(graph[root]),{tags[j] for j in adj[i]})
        collided=(0,)*12
        self.assertEqual(tag_exchange(adj,collided),(None,)*12)
        self.assertEqual(tag_exchange(adj,(0,0)+tuple(range(2,12))),(None,)*12)

    def test_relabelling_and_flat_encoding(self):
        edges,_,_=rewiring_control()
        adj=adjacency(6,edges)
        baseline=raw_terms(adj,3)
        for p in permutations(range(6)):
            renamed=adjacency(6,((p[a],p[b]) for a,b in edges))
            raw=raw_terms(renamed,3)
            self.assertEqual(tuple(raw[p[i]] for i in range(6)),baseline)
            self.assertEqual(equality_signature(raw),equality_signature(flat_terms(renamed,3)))

if __name__=='__main__': unittest.main()
