import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS characters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    race TEXT NOT NULL DEFAULT '',
    bio TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    location TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (chat_id, user_id)
);
CREATE TABLE IF NOT EXISTS stats (
    character_id INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    value INTEGER NOT NULL,
    PRIMARY KEY (character_id, name)
);
CREATE TABLE IF NOT EXISTS inventory (
    character_id INTEGER NOT NULL REFERENCES characters(id) ON DELETE CASCADE,
    item TEXT NOT NULL,
    qty INTEGER NOT NULL,
    PRIMARY KEY (character_id, item)
);
CREATE TABLE IF NOT EXISTS locations (
    chat_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (chat_id, name)
);
CREATE TABLE IF NOT EXISTS world (
    chat_id INTEGER PRIMARY KEY,
    day INTEGER NOT NULL DEFAULT 1,
    part INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    run_at TEXT NOT NULL,
    text TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS activity (
    chat_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    messages INTEGER NOT NULL DEFAULT 0,
    symbols INTEGER NOT NULL DEFAULT 0,
    last_at TEXT,
    PRIMARY KEY (chat_id, user_id)
);
CREATE TABLE IF NOT EXISTS warns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class Database:
    def __init__(self, path: str):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def execute(self, sql: str, params=()) -> sqlite3.Cursor:
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur

    def one(self, sql: str, params=()):
        return self.conn.execute(sql, params).fetchone()

    def all(self, sql: str, params=()):
        return self.conn.execute(sql, params).fetchall()

    # персонажи

    def get_character(self, chat_id: int, user_id: int):
        return self.one("SELECT * FROM characters WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))

    def get_character_by_id(self, char_id: int):
        return self.one("SELECT * FROM characters WHERE id = ?", (char_id,))

    def submit_character(self, chat_id: int, user_id: int, name: str, race: str, bio: str) -> int:
        # повторная анкета перезаписывает старую и снова уходит на проверку
        self.execute(
            "INSERT INTO characters (chat_id, user_id, name, race, bio, status) VALUES (?, ?, ?, ?, ?, 'pending') "
            "ON CONFLICT (chat_id, user_id) DO UPDATE SET name = excluded.name, race = excluded.race, "
            "bio = excluded.bio, status = 'pending'",
            (chat_id, user_id, name, race, bio),
        )
        return self.get_character(chat_id, user_id)["id"]

    def set_character_status(self, char_id: int, status: str):
        self.execute("UPDATE characters SET status = ? WHERE id = ?", (status, char_id))

    def pending_characters(self, chat_id: int):
        return self.all("SELECT * FROM characters WHERE chat_id = ? AND status = 'pending' ORDER BY id", (chat_id,))

    def approved_character(self, chat_id: int, user_id: int):
        return self.one(
            "SELECT * FROM characters WHERE chat_id = ? AND user_id = ? AND status = 'approved'", (chat_id, user_id)
        )

    # характеристики

    def get_stats(self, char_id: int):
        return self.all("SELECT name, value FROM stats WHERE character_id = ? ORDER BY name", (char_id,))

    def set_stat(self, char_id: int, name: str, value: int):
        self.execute(
            "INSERT INTO stats (character_id, name, value) VALUES (?, ?, ?) "
            "ON CONFLICT (character_id, name) DO UPDATE SET value = excluded.value",
            (char_id, name, value),
        )

    # инвентарь

    def get_inventory(self, char_id: int):
        return self.all("SELECT item, qty FROM inventory WHERE character_id = ? ORDER BY item", (char_id,))

    def add_item(self, char_id: int, item: str, qty: int = 1):
        self.execute(
            "INSERT INTO inventory (character_id, item, qty) VALUES (?, ?, ?) "
            "ON CONFLICT (character_id, item) DO UPDATE SET qty = qty + excluded.qty",
            (char_id, item, qty),
        )

    def remove_item(self, char_id: int, item: str, qty: int = 1) -> bool:
        row = self.one("SELECT qty FROM inventory WHERE character_id = ? AND item = ?", (char_id, item))
        if not row or row["qty"] < qty:
            return False
        if row["qty"] == qty:
            self.execute("DELETE FROM inventory WHERE character_id = ? AND item = ?", (char_id, item))
        else:
            self.execute(
                "UPDATE inventory SET qty = qty - ? WHERE character_id = ? AND item = ?", (qty, char_id, item)
            )
        return True

    # локации

    def add_location(self, chat_id: int, name: str, description: str):
        self.execute(
            "INSERT INTO locations (chat_id, name, description) VALUES (?, ?, ?) "
            "ON CONFLICT (chat_id, name) DO UPDATE SET description = excluded.description",
            (chat_id, name, description),
        )

    def get_locations(self, chat_id: int):
        return self.all("SELECT * FROM locations WHERE chat_id = ? ORDER BY name", (chat_id,))

    def find_location(self, chat_id: int, name: str):
        # без учёта регистра, чтобы /go таверна тоже работало
        for loc in self.get_locations(chat_id):
            if loc["name"].lower() == name.lower():
                return loc
        return None

    def move_character(self, char_id: int, location: str):
        self.execute("UPDATE characters SET location = ? WHERE id = ?", (location, char_id))

    # время мира: день и часть суток (0 утро, 1 день, 2 вечер, 3 ночь)

    def get_world(self, chat_id: int) -> tuple[int, int]:
        row = self.one("SELECT day, part FROM world WHERE chat_id = ?", (chat_id,))
        return (row["day"], row["part"]) if row else (1, 0)

    def set_world(self, chat_id: int, day: int, part: int):
        self.execute(
            "INSERT INTO world (chat_id, day, part) VALUES (?, ?, ?) "
            "ON CONFLICT (chat_id) DO UPDATE SET day = excluded.day, part = excluded.part",
            (chat_id, day, part),
        )

    # события по расписанию, run_at хранится в UTC

    def add_event(self, chat_id: int, run_at: str, text: str) -> int:
        cur = self.execute("INSERT INTO events (chat_id, run_at, text) VALUES (?, ?, ?)", (chat_id, run_at, text))
        return cur.lastrowid

    def upcoming_events(self, chat_id: int):
        return self.all(
            "SELECT * FROM events WHERE chat_id = ? AND done = 0 ORDER BY run_at LIMIT 20", (chat_id,)
        )

    def delete_event(self, chat_id: int, event_id: int) -> bool:
        cur = self.execute("DELETE FROM events WHERE id = ? AND chat_id = ? AND done = 0", (event_id, chat_id))
        return cur.rowcount > 0

    def due_events(self, now: str):
        return self.all("SELECT * FROM events WHERE done = 0 AND run_at <= ? ORDER BY run_at", (now,))

    def mark_event_done(self, event_id: int):
        self.execute("UPDATE events SET done = 1 WHERE id = ?", (event_id,))

    # активность

    def track_message(self, chat_id: int, user_id: int, symbols: int):
        self.execute(
            "INSERT INTO activity (chat_id, user_id, messages, symbols, last_at) "
            "VALUES (?, ?, 1, ?, datetime('now')) "
            "ON CONFLICT (chat_id, user_id) DO UPDATE SET messages = messages + 1, "
            "symbols = symbols + excluded.symbols, last_at = excluded.last_at",
            (chat_id, user_id, symbols),
        )

    def get_activity(self, chat_id: int, user_id: int):
        return self.one("SELECT * FROM activity WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))

    def top_characters(self, chat_id: int, limit: int = 10):
        return self.all(
            "SELECT c.name, a.messages, a.symbols FROM characters c "
            "JOIN activity a ON a.chat_id = c.chat_id AND a.user_id = c.user_id "
            "WHERE c.chat_id = ? AND c.status = 'approved' ORDER BY a.messages DESC LIMIT ?",
            (chat_id, limit),
        )

    # предупреждения

    def add_warn(self, chat_id: int, user_id: int, reason: str) -> int:
        self.execute("INSERT INTO warns (chat_id, user_id, reason) VALUES (?, ?, ?)", (chat_id, user_id, reason))
        return self.count_warns(chat_id, user_id)

    def count_warns(self, chat_id: int, user_id: int) -> int:
        row = self.one("SELECT COUNT(*) AS n FROM warns WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))
        return row["n"]

    def get_warns(self, chat_id: int, user_id: int):
        return self.all("SELECT * FROM warns WHERE chat_id = ? AND user_id = ? ORDER BY id", (chat_id, user_id))

    def remove_last_warn(self, chat_id: int, user_id: int) -> bool:
        cur = self.execute(
            "DELETE FROM warns WHERE id = (SELECT MAX(id) FROM warns WHERE chat_id = ? AND user_id = ?)",
            (chat_id, user_id),
        )
        return cur.rowcount > 0

    def clear_warns(self, chat_id: int, user_id: int):
        self.execute("DELETE FROM warns WHERE chat_id = ? AND user_id = ?", (chat_id, user_id))

    def characters_by_location(self, chat_id: int):
        return self.all(
            "SELECT name, location FROM characters WHERE chat_id = ? AND status = 'approved' "
            "ORDER BY location, name",
            (chat_id,),
        )
