"""Данные для первого запуска и работа с SQLite. Все профили вымышлены."""
from pathlib import Path
import sqlite3

DB = Path(__file__).with_name("lightrec.sqlite3")
PRODUCTS = [
    # Название, группа, стиль, цена, цвет, силуэт
    ("Рубашка Oxford", "Рубашки", "Классика", 4590, "#acc6d9", "shirt"),
    ("Брюки со стрелками", "Брюки", "Классика", 6290, "#434955", "pants"),
    ("Пиджак из шерсти", "Верхняя одежда", "Классика", 14990, "#324362", "jacket"),
    ("Поло из хлопка", "Футболки", "Повседневный", 3290, "#467361", "polo"),
    ("Чиносы песочные", "Брюки", "Повседневный", 5290, "#c6a783", "pants"),
    ("Джемпер с косами", "Трикотаж", "Классика", 5990, "#83514e", "knit"),
    ("Куртка-бомбер", "Верхняя одежда", "Спорт", 8990, "#67744f", "jacket"),
    ("Худи с капюшоном", "Трикотаж", "Спорт", 4990, "#7d859d", "hood"),
    ("Футболка Basic", "Футболки", "Повседневный", 1890, "#a3b6ac", "tee"),
    ("Джинсы прямые", "Брюки", "Повседневный", 6490, "#517395", "pants"),
    ("Льняная рубашка", "Рубашки", "Повседневный", 5490, "#ddccaf", "shirt"),
    ("Кардиган на пуговицах", "Трикотаж", "Классика", 6790, "#9b785f", "cardigan"),
    ("Джоггеры", "Брюки", "Спорт", 3790, "#4c5559", "pants"),
    ("Свитшот свободный", "Трикотаж", "Спорт", 4190, "#b47354", "knit"),
    ("Плащ двубортный", "Верхняя одежда", "Классика", 11990, "#b29b7b", "coat"),
    ("Футболка в полоску", "Футболки", "Повседневный", 2490, "#547578", "stripe"),
]
NAMES = ["Иван", "Анна", "Максим", "Вера", "Олег", "Юлия",
         "Артём", "Мария", "Саша", "Дарья", "Павел", "Ирина", "Новый профиль"]
# Номер строки совпадает с индексом в NAMES, номер столбца с индексом в PRODUCTS. Ноль означает пропуск.
RATINGS = [
    [5,5,4,4,0,5,0,1,0,3,0,0,0,0,0,0],
    [5,4,5,4,4,5,0,2,0,3,0,5,0,0,5,0],
    [4,5,5,0,4,5,1,0,2,0,0,4,0,0,5,0],
    [5,5,4,3,0,4,0,1,0,3,4,5,0,0,4,0],
    [2,1,0,4,4,0,5,5,5,4,0,0,5,4,0,0],
    [0,0,1,3,0,0,5,5,4,4,0,0,4,5,0,4],
    [1,0,0,0,2,1,4,5,5,5,0,0,5,5,0,4],
    [0,2,0,5,5,3,0,3,5,4,5,0,0,0,0,5],
    [4,0,2,5,5,0,3,0,4,4,5,2,0,0,0,5],
    [3,3,0,5,4,3,0,0,4,5,5,0,0,2,0,4],
    [0,5,5,0,3,4,2,0,0,0,3,5,0,0,5,1],
    [0,0,0,3,2,0,5,4,5,5,0,0,5,5,0,3],
    [0]*16,
]


def initialize(path=DB):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS profiles(id INTEGER PRIMARY KEY, name TEXT UNIQUE)")
        db.execute("""CREATE TABLE IF NOT EXISTS ratings(
            user_id INTEGER REFERENCES profiles(id), item INTEGER NOT NULL,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            PRIMARY KEY(user_id, item))""")
        if not db.execute("SELECT 1 FROM profiles LIMIT 1").fetchone():
            db.executemany("INSERT INTO profiles VALUES (?, ?)", enumerate(NAMES))
            db.executemany("INSERT INTO ratings VALUES (?, ?, ?)",
                           [(u, i, r) for u, row in enumerate(RATINGS)
                            for i, r in enumerate(row) if r])


def read(path=DB):
    with sqlite3.connect(path) as db:
        names = [r[0] for r in db.execute("SELECT name FROM profiles ORDER BY id")]
        matrix = [[0]*len(PRODUCTS) for _ in names]
        for u, i, r in db.execute("SELECT user_id, item, rating FROM ratings"):
            matrix[u][i] = r
    return names, matrix


def create(name, path=DB):
    name = " ".join(name.split())
    if not 1 <= len(name) <= 32:
        raise ValueError("Имя должно содержать от 1 до 32 символов")
    with sqlite3.connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] >= 100:
            raise ValueError("Уже создано 100 профилей. Выберите существующий профиль.")
        try:
            return db.execute("INSERT INTO profiles(name) VALUES (?)", (name,)).lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("Такое имя уже есть") from None


def rate(u, i, r, path=DB):
    if not 0 <= i < len(PRODUCTS) or not 0 <= r <= 5:
        raise ValueError("Проверьте товар и оценку")
    with sqlite3.connect(path) as db:
        if not db.execute("SELECT 1 FROM profiles WHERE id=?", (u,)).fetchone():
            raise ValueError("Профиль не найден")
        if r:
            db.execute("INSERT OR REPLACE INTO ratings VALUES (?, ?, ?)", (u, i, r))
        else:
            db.execute("DELETE FROM ratings WHERE user_id=? AND item=?", (u, i))
