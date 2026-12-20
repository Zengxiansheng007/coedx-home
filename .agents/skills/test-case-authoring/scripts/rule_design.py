"""Constrained pairwise supplementation after selection of mandatory business scenarios."""
from itertools import combinations, product


def plan_pairs(parameters, invalid, mandatory):
    """Keep all required rows, then complete uncovered pairs with valid values only."""
    if len(parameters) < 2 or any(not isinstance(vals, list) or not vals or len(vals) != len(set(vals))
                                 for vals in parameters.values()):
        raise ValueError("Provide at least two parameters with distinct ordered values")
    for row in [*invalid, *mandatory]:
        if not row or any(name not in parameters or value not in parameters[name] for name, value in row.items()):
            raise ValueError(f"Unknown parameter or value: {row}")

    covered, rows = set(), []

    def allowed(row):
        return not any(rule.items() <= row.items() for rule in invalid)

    def include(row):
        if row.keys() != parameters.keys() or not allowed(row):
            raise ValueError(f"Invalid or incomplete mandatory combination: {row}")
        if row not in rows:
            rows.append({name: row[name] for name in parameters})
            covered.update(frozenset(pair) for pair in combinations(row.items(), 2))

    def complete(row):
        if not allowed(row):
            return None
        if len(row) == len(parameters):
            return row
        key = next(name for name in parameters if name not in row)

        def cost(value):
            return sum(frozenset((item, (key, value))) in covered for item in row.items())

        for value in sorted(parameters[key], key=cost):
            result = complete({**row, key: value})
            if result is not None:
                return result
        return None

    for row in mandatory:
        include(row)
    for a, b in combinations(parameters, 2):
        for x, y in product(parameters[a], parameters[b]):
            seed = {a: x, b: y}
            if frozenset(seed.items()) not in covered:
                row = complete(seed)
                if row is not None:
                    include(row)
    if not rows:
        raise ValueError("Constraints exclude every combination")
    return rows
