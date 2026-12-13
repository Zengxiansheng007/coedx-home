"""Read (requirement, acceptance) pairs without collapsing repeated references."""


def clause_pairs(checks):
    return [(req.split('#')[1], ac.split('#')[1]) for check in checks
            for req in check['requirement_refs'] for ac in check['acceptance_refs']]
