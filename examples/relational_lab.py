"""No assigned self: discover distinguishable roles and test interpretations."""
from rid_identity.relational import Engine, operation_roles, reflexive_predictions


def main():
    with Engine() as engine:
        models = {'preserving': {'ordinary':'a','diagnose':'a'},
                  'reversing': {'ordinary':'a','diagnose':'b'}}
        engine.observe('ordinary','a')
        first = engine.audit(models)
        print('Compatible interpretations:', first['compatible'])
        print('Discriminating experiments:', first['diagnostics'])
        # Independent simulated observation, not generated from the preferred model.
        engine.observe('diagnose','b')
        print('After diagnosis:', engine.audit(models)['compatible'])
        zero = {'x':'0','y':'0'}
        for _ in range(2):
            engine.probe('lab','x',zero,dict(zero,x='1'),zero,dict(zero,y='1'))
            engine.probe('lab','y',zero,dict(zero,y='1'),zero,dict(zero,x='1'))
        report = engine.causal_report('lab')
        print('Reciprocal candidates:', [c['members'] for c in report['reciprocal_candidates']])
        print('Identity:', report['identity'])
    labels = 'abcd'
    operation = {a:{b:labels[i^j] for j,b in enumerate(labels)} for i,a in enumerate(labels)}
    print('Structural roles:', operation_roles(operation))
    print('Reflexive prediction:', reflexive_predictions({'a':'b','b':'a'}))


if __name__ == '__main__':
    main()
