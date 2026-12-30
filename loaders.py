"""Read almost any tabular file into a DataFrame, with plain-language notes about what was converted."""
import io, csv, json, os, sqlite3, tempfile
import pandas as pd

EXTS = ["csv", "tsv", "txt", "psv", "xlsx", "xlsm", "xls", "json", "jsonl", "ndjson", "parquet", "feather",
        "xml", "html", "htm", "sqlite", "sqlite3", "db"]
ENCODINGS = ("utf-8-sig", "cp1252", "latin-1")
FRIENDLY = "CSV, TSV, TXT, Excel, JSON, JSON Lines, Parquet, Feather, XML, HTML tables and SQLite"


class MemFile(io.BytesIO):
    """A named in-memory file, so an upload survives moving between wizard steps."""
    def __init__(self, name, data):
        super().__init__(data)
        self.name, self.size = name, len(data)


def _ext(file):
    name = str(getattr(file, "name", file)).lower()
    return name.rsplit(".", 1)[-1] if "." in name else ""


def _data(file):
    if hasattr(file, "getvalue"):
        return file.getvalue()
    if hasattr(file, "read"):
        file.seek(0)
        b = file.read()
        file.seek(0)
        return b
    with open(file, "rb") as f:
        return f.read()


def _decode(b):
    for enc in ENCODINGS:
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("latin-1", errors="replace")


def _sqlite(data, table=None):
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as t:
        t.write(data)
        path = t.name
    try:
        con = sqlite3.connect(path)
        try:
            names = [r[0] for r in con.execute(
                "select name from sqlite_master where type in ('table','view') and name not like 'sqlite_%' order by name")]
            if table is None:
                return names, None
            name = table if table in names else (names[0] if names else None)
            if name is None:
                raise ValueError("This database has no tables.")
            return names, pd.read_sql_query('select * from "' + name.replace('"', '""') + '"', con)
        finally:
            con.close()
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def choices(file):
    """Sheets, tables or HTML tables to pick from, or None when there is only one."""
    e = _ext(file)
    try:
        if e in ("xlsx", "xlsm", "xls"):
            names = pd.ExcelFile(io.BytesIO(_data(file))).sheet_names
            return names if len(names) > 1 else None
        if e in ("sqlite", "sqlite3", "db"):
            names, _ = _sqlite(_data(file))
            return names if len(names) > 1 else None
        if e in ("html", "htm"):
            tabs = pd.read_html(io.StringIO(_decode(_data(file))))
            return [f"Table {i + 1} ({t.shape[0]} rows, {t.shape[1]} columns)" for i, t in enumerate(tabs)] if len(tabs) > 1 else None
    except Exception:
        return None
    return None


def _read_text_table(data, e, notes):
    for enc in ENCODINGS:
        sample = data[:50000].decode(enc, errors="ignore")
        delim = {"tsv": "\t", "psv": "|"}.get(e)
        if delim is None:
            try:
                delim = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
            except csv.Error:
                delim = ","
        try:
            try:
                df = pd.read_csv(io.BytesIO(data), sep=delim, encoding=enc, low_memory=False)
            except pd.errors.ParserError:
                df = pd.read_csv(io.BytesIO(data), sep=delim, encoding=enc, engine="python", on_bad_lines="skip")
                notes.append("Skipped some malformed lines that did not fit the columns")
        except UnicodeDecodeError:
            continue
        if df.shape[1] == 1:
            head = str(df.columns[0])
            for d in (";", "\t", "|", ","):
                if d in head and d != delim:
                    df = pd.read_csv(io.BytesIO(data), sep=d, encoding=enc, low_memory=False)
                    delim = d
                    break
        if enc != "utf-8-sig":
            notes.append(f"Read the text using {enc} encoding")
        if delim != ",":
            notes.append(f"Detected '{'tab' if delim == chr(9) else delim}' as the column separator")
        return df
    raise ValueError("This text file could not be decoded. Try saving it as UTF-8 CSV.")


def _read_json(data, notes):
    text = _decode(data)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        try:
            notes.append("Read as JSON Lines (one record per line)")
            return pd.read_json(io.StringIO(text), lines=True)
        except ValueError:
            raise ValueError("This JSON file could not be read. It should be a list of records or one record per line.")
    recs = None
    if isinstance(obj, list):
        recs = obj
    elif isinstance(obj, dict):
        lists = [(k, v) for k, v in obj.items() if isinstance(v, list) and v and isinstance(v[0], dict)]
        if lists:
            k, recs = max(lists, key=lambda kv: len(kv[1]))
            notes.append(f"Used the list of records stored under '{k}'")
        elif obj and all(isinstance(v, list) for v in obj.values()):
            return pd.DataFrame(obj)
        else:
            recs = [obj]
    if recs and all(isinstance(r, dict) for r in recs):
        if any(isinstance(v, dict) for r in recs[:50] for v in r.values()):
            notes.append("Flattened nested fields into separate columns")
        return pd.json_normalize(recs, sep="_")
    return pd.DataFrame({"value": recs or []})


def _tidy(df, notes):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [" ".join(map(str, c)).strip() for c in df.columns]
        notes.append("Combined multi-row headers into single column names")
    seen, cols = {}, []
    for c in df.columns:
        c = str(c).strip() or "column"
        n = seen.get(c, 0)
        cols.append(c if n == 0 else f"{c}_{n}")
        seen[c] = n + 1
    df.columns = cols
    if cols and cols[0] == "Unnamed: 0" and pd.api.types.is_integer_dtype(df.iloc[:, 0]) and df.iloc[:, 0].is_monotonic_increasing:
        df = df.drop(columns=cols[0])
        notes.append("Dropped a leftover index column")
    rows, ncols = len(df), df.shape[1]
    df = df.dropna(how="all").dropna(axis=1, how="all")
    if len(df) < rows:
        notes.append(f"Removed {rows - len(df)} completely empty rows")
    if df.shape[1] < ncols:
        notes.append(f"Removed {ncols - df.shape[1]} completely empty columns")
    for c in df.columns:
        if df[c].dtype == object and df[c].map(lambda v: isinstance(v, (list, dict))).any():
            df[c] = df[c].map(lambda v: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
            notes.append(f"Turned list values in '{c}' into text")
    if df.empty:
        raise ValueError("The file has no data rows.")
    return df.reset_index(drop=True)


def load_any(file, choice=None):
    """Returns (DataFrame, notes). Raises ValueError with a plain-language message."""
    e, data, notes = _ext(file), _data(file), []
    if not data:
        raise ValueError("The file is empty.")
    if e in ("csv", "tsv", "txt", "psv"):
        df = _read_text_table(data, e, notes)
    elif e in ("xlsx", "xlsm", "xls"):
        try:
            xl = pd.ExcelFile(io.BytesIO(data))
        except ImportError:
            raise ValueError("Old .xls files need an extra package. Save the file as .xlsx or .csv and upload it again.")
        sheet = choice if choice in xl.sheet_names else xl.sheet_names[0]
        df = xl.parse(sheet)
        notes.append(f"Used sheet '{sheet}'" + (f" (the file has {len(xl.sheet_names)} sheets)" if len(xl.sheet_names) > 1 else ""))
    elif e == "json":
        df = _read_json(data, notes)
    elif e in ("jsonl", "ndjson"):
        df = pd.read_json(io.BytesIO(data), lines=True)
        notes.append("Read as JSON Lines (one record per line)")
    elif e == "parquet":
        df = pd.read_parquet(io.BytesIO(data))
    elif e == "feather":
        df = pd.read_feather(io.BytesIO(data))
    elif e == "xml":
        df = pd.read_xml(io.BytesIO(data))
        notes.append("Converted XML records into rows")
    elif e in ("html", "htm"):
        tabs = pd.read_html(io.StringIO(_decode(data)))
        i = 0
        if choice and choice.startswith("Table "):
            try:
                i = int(choice.split()[1]) - 1
            except ValueError:
                i = 0
        df = tabs[min(i, len(tabs) - 1)]
        notes.append(f"Used HTML table {min(i, len(tabs) - 1) + 1} of {len(tabs)}")
    elif e in ("sqlite", "sqlite3", "db"):
        names, df = _sqlite(data, choice or "")
        notes.append(f"Used database table '{choice if choice in names else names[0]}'" + (f" (the file has {len(names)} tables)" if len(names) > 1 else ""))
    else:
        raise ValueError(f"'.{e}' files are not supported yet. Supported: {FRIENDLY}.")
    return _tidy(df, notes), notes
