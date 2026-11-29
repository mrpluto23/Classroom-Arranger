"""Core logic: load students, randomly assign to rooms (respecting capacity), look them up."""
import random
import unicodedata
import pandas as pd

SAVE_FILE = "assignments.csv"


def load_students(file) -> pd.DataFrame:
    """Read an Excel file and return a DataFrame with columns: number, name."""
    raw = pd.read_excel(file, header=None, dtype=str)

    # Find the header row (university exports have title blocks above it) and the
    # columns holding the student number and the name.
    num_idx = name_idx = hdr_row = None
    for i in range(min(len(raw), 30)):
        cells = {j: _norm(v) for j, v in raw.iloc[i].items() if isinstance(v, str)}
        n = next((j for j, v in cells.items() if "ogrenci no" in v or "student number" in v
                  or "student no" in v or v in ("no", "numara", "number")), None)
        m = next((j for j, v in cells.items() if "adi soyadi" in v or "student name" in v
                  or v in ("name", "ad", "isim", "ad soyad")), None)
        if n is not None and m is not None:
            num_idx, name_idx, hdr_row = n, m, i
            break
    if hdr_row is None:
        raise ValueError("Could not find the header row. The file needs columns like "
                         "'Öğrenci No' / 'Student Number' and 'Adı Soyadı' / 'Student Name'.")

    body = raw.iloc[hdr_row + 1:]
    out = pd.DataFrame({
        "number": body[num_idx].astype(str).str.strip().str.replace(r"\.0$", "", regex=True),
        "name": body[name_idx].astype(str).str.strip(),
    })
    # keep only real student rows (skips page footers like "2/2" and blank rows)
    out = out[out["number"].str.fullmatch(r"\d{4,}") & (out["name"].str.lower() != "nan")]
    if out["number"].duplicated().any():
        dups = out.loc[out["number"].duplicated(), "number"].unique()[:5]
        raise ValueError(f"Duplicate student numbers found, e.g. {', '.join(dups)}")
    return out.reset_index(drop=True)


def assign_rooms(students: pd.DataFrame, rooms: list[tuple[str, int]], seed=None) -> pd.DataFrame:
    """Randomly assign each student to a room without exceeding any capacity.

    Every seat in every room is one slot; we pick len(students) slots uniformly
    at random and hand them out to shuffled students.
    """
    rooms = [(str(n).strip(), int(c)) for n, c in rooms if str(n).strip() and int(c) > 0]
    total = sum(c for _, c in rooms)
    if total < len(students):
        raise ValueError(f"Not enough capacity: {len(students)} students but only {total} seats.")

    rng = random.Random(seed)
    seats = [name for name, cap in rooms for _ in range(cap)]
    chosen = rng.sample(seats, len(students))
    result = students.copy()
    result["room"] = chosen
    return result


def save(df: pd.DataFrame, path: str = SAVE_FILE) -> None:
    df.to_csv(path, index=False, encoding="utf-8-sig")


def load_saved(path: str = SAVE_FILE):
    try:
        return pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    except FileNotFoundError:
        return None


def _norm(s: str) -> str:
    """Case-insensitive, Turkish-safe: İ/I/ı/i all match, and ş/ğ/ç/ö/ü match s/g/c/o/u."""
    s = str(s).replace("İ", "I").replace("ı", "i")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return " ".join(s.split()).casefold()


def lookup(df: pd.DataFrame, number: str = "", name: str = "") -> pd.DataFrame:
    """Find students by number (exact) and/or name (case-insensitive, partial)."""
    number, name = number.strip(), _norm(name)
    mask = pd.Series(True, index=df.index)
    if number:
        mask &= df["number"].str.strip() == number
    if name:
        mask &= df["name"].map(_norm).str.contains(name, regex=False)
    if not number and not name:
        return df.iloc[0:0]
    return df[mask]



