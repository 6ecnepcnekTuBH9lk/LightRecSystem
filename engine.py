"""Математика LightRecSystem. Индексы внутри матриц начинаются с нуля."""
from math import sqrt


def mean(row):
    known = [x for x in row if x]
    return sum(known) / len(known) if known else None


def cosine(a, b):
    if len(a) != len(b):
        raise ValueError("Разные размерности")
    dot = aa = bb = 0
    for x, y in zip(a, b):
        dot += x * y
        aa += x * x
        bb += y * y
    return dot / sqrt(aa * bb) if aa and bb else 0.0


def similarities(rows):
    n = len(rows)
    matrix = [[0.0] * n for _ in rows]
    for i in range(n):
        for j in range(i, n):
            matrix[i][j] = matrix[j][i] = cosine(rows[i], rows[j])
    return matrix


def distances(sim):
    # Для пустого профиля сходство принято равным 0, диагональ расстояний нулевая.
    return [[0.0 if i == j else 1 - s for j, s in enumerate(row)]
            for i, row in enumerate(sim)]


def clusters(sim, threshold):
    """Одиночная связь: компоненты связности при s >= threshold."""
    remaining = set(range(len(sim)))
    groups = []
    while remaining:
        start = min(remaining)
        remaining.remove(start)
        group = [start]
        for u in group:
            for v in sorted(remaining):
                if sim[u][v] >= threshold:
                    group.append(v)
                    remaining.remove(v)
        groups.append(sorted(group))
    return groups


def sparse(matrix):
    values, rows, cols, ptr = [], [], [], [0]
    for i, row in enumerate(matrix):
        for j, value in enumerate(row):
            if value:
                values.append(value)
                rows.append(i)
                cols.append(j)
        ptr.append(len(values))
    width = max((b - a for a, b in zip(ptr, ptr[1:])), default=0)
    ev, ec = [], []
    for a, b in zip(ptr, ptr[1:]):
        pad = [0] * (width - (b - a))
        ev.append(values[a:b] + pad)
        ec.append(cols[a:b] + pad)
    return {"COO": {"Value": values, "Row": rows, "Col": cols},
            "CSR": {"Value": values, "Col": cols, "RowIndex": ptr},
            "ELLPACK": {"Values": ev, "Column": ec, "Width": width}}


def restore(formats, n, m):
    """Независимо восстановить каждое из трёх представлений."""
    output = {}
    for name, data in formats.items():
        a = [[0] * m for _ in range(n)]
        if name == "COO":
            for i, j, x in zip(data["Row"], data["Col"], data["Value"]):
                a[i][j] = x
        elif name == "CSR":
            ptr = data["RowIndex"]
            for i in range(n):
                for t in range(ptr[i], ptr[i + 1]):
                    a[i][data["Col"][t]] = data["Value"][t]
        else:
            for i in range(n):
                for j, x in zip(data["Column"][i], data["Values"][i]):
                    if x:
                        a[i][j] = x
        output[name] = a
    return output


def combine(a, b):
    return a + b * (1 - a)


def confidence(first, second):
    md = combine(first[0], second[0])
    mnd = combine(first[1], second[1])
    return {"md": md, "mnd": mnd, "ku": md - mnd}


def evidence(value):
    # Учебная шкала: 3 нейтрально, крайняя оценка даёт максимум 0,8.
    x = 0 if value is None else (value - 3) * 0.4
    return max(0, x), max(0, -x)


def user_based(row, averages, neighbors):
    # neighbors: (индекс, сходство, оценка)
    denominator = sum(abs(s) for _, s, _ in neighbors)
    if not denominator or mean(row) is None:
        return None
    correction = sum(s * (r - averages[v]) for v, s, r in neighbors)
    return mean(row) + correction / denominator


def item_based(neighbors):
    denominator = sum(abs(s) for _, s, _ in neighbors)
    if not denominator:
        return None
    return sum(s * r for _, s, r in neighbors) / denominator


class Recommender:
    def __init__(self, ratings):
        if not ratings or not ratings[0] or any(len(r) != len(ratings[0]) for r in ratings):
            raise ValueError("Нужна прямоугольная матрица")
        self.rows = ratings
        self.cols = [list(col) for col in zip(*ratings)]
        self.users = similarities(self.rows)
        self.items = similarities(self.cols)
        self.avg = [mean(row) for row in self.rows]
        self.pop = [mean(col) for col in self.cols]

    def predict(self, u, i, k=3, threshold=0.4):
        row = self.rows[u]
        people = [(v, s, self.rows[v][i]) for v, s in enumerate(self.users[u])
                  if v != u and s > 0 and self.rows[v][i]]
        people.sort(key=lambda t: (-t[1], t[0]))
        people = people[:k]
        goods = [(j, s, row[j]) for j, s in enumerate(self.items[i])
                 if j != i and s >= threshold and s > 0 and row[j]]
        goods.sort(key=lambda t: (-t[1], t[0]))
        raw = user_based(row, self.avg, people)
        ub = min(5, max(1, raw)) if raw is not None else None
        ib = item_based(goods)
        known = [x for x in (ub, ib) if x is not None]
        hybrid = sum(known) / len(known) if known else None
        return dict(index=i, user=ub, item=ib, hybrid=hybrid, raw=raw,
                    average=self.pop[i], people=people, goods=goods,
                    **confidence(evidence(ub), evidence(ib)))

    def rank(self, u, mode="hybrid", k=3, threshold=0.4):
        results = []
        for i, rating in enumerate(self.rows[u]):
            if rating:
                continue
            rec = self.predict(u, i, k, threshold)
            source = mode
            if rec[mode] is None:
                source = "average"
            if rec[source] is not None:
                rec.update(score=rec[source], source=source)
                results.append(rec)
        return sorted(results, key=lambda r: (-r["score"], r["index"]))

    def analysis(self, cutoff=0.85, minimum=0):
        users = [u for u, avg in enumerate(self.avg) if avg is not None]
        items = [i for i, avg in enumerate(self.pop) if avg is not None and avg >= minimum]
        filtered = [[self.rows[u][i] for i in items] for u in users]
        enc = sparse(filtered)
        decoded = restore(enc, len(users), len(items))
        active = [[self.users[u][v] for v in users] for u in users]
        groups = [[users[v] for v in g] for g in clusters(active, cutoff)]
        return dict(users=self.users, items=self.items, ud=distances(self.users),
                    id=distances(self.items), groups=groups, formats=enc,
                    retained_users=users, retained_items=items, filtered=filtered,
                    checked=all(x == filtered for x in decoded.values()))
