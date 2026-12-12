PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS kriteria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode TEXT NOT NULL UNIQUE,
    nama TEXT NOT NULL UNIQUE,
    tipe TEXT NOT NULL CHECK (tipe IN ('benefit', 'cost')),
    bobot REAL NOT NULL CHECK (bobot > 0),
    satuan TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS alternatif (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL UNIQUE,
    model TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS nilai_alternatif (
    alternatif_id INTEGER NOT NULL,
    kriteria_id INTEGER NOT NULL,
    nilai REAL NOT NULL,
    PRIMARY KEY (alternatif_id, kriteria_id),
    FOREIGN KEY (alternatif_id) REFERENCES alternatif(id) ON DELETE CASCADE,
    FOREIGN KEY (kriteria_id) REFERENCES kriteria(id) ON DELETE CASCADE
);
