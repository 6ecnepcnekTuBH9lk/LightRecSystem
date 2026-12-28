"""Проверка прогнозов на исходных оценках из data.py без обращения к SQLite."""
from data import RATINGS
from engine import Recommender


def evaluate(matrix=RATINGS):
    modes = ("average", "user", "item", "hybrid")
    records = {m: [] for m in modes}
    for u, row in enumerate(matrix):
        for i, actual in enumerate(row):
            if not actual:
                continue
            train = [r[:] for r in matrix]
            train[u][i] = 0
            rec = Recommender(train).predict(u, i)
            for mode in modes:
                prediction = rec[mode]
                fallback = prediction is None
                if fallback:
                    prediction = rec["average"]
                if prediction is not None:
                    records[mode].append((abs(prediction - actual), fallback))
    return {m: (len(v), sum(f for _, f in v),
                sum(err for err, _ in v) / len(v) if v else None)
            for m, v in records.items()}


if __name__ == "__main__":
    print("Метод      Прогнозы  Замены     MAE")
    for method, (n, fallback, mae) in evaluate().items():
        print(f"{method:10} {n:5} {fallback:8} {mae:10.4f}")
