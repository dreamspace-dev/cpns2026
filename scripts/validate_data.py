#!/usr/bin/env python3
"""Validasi data/data.json terhadap skema dan data/peta.json."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

REQUIRED_STR_FIELDS = ("k", "ref", "j", "i", "u", "x")
NONEMPTY_STR_FIELDS = ("k", "ref", "j", "i")
REQUIRED_INT_FIELDS = ("n", "a", "l", "d", "p", "s")
ALL_REQUIRED_FIELDS = REQUIRED_STR_FIELDS + REQUIRED_INT_FIELDS
ALLOWED_K = ("kehutanan", "koperasi", "hukum", "kelautan", "diktisaintek", "intelijen")
ALLOWED_V = ("S1", "S2")


def is_non_neg_int(val):
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0


def validate(data_path: Path, peta_path: Path):
    errors = []

    try:
        with data_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        return [f"Gagal membaca {data_path}: {exc}"], {}

    try:
        with peta_path.open("r", encoding="utf-8") as f:
            peta = json.load(f)
    except Exception as exc:
        return [f"Gagal membaca {peta_path}: {exc}"], {}

    if not isinstance(data, list):
        return [f"{data_path} harus berupa array JSON (list)."], {}

    if not isinstance(peta, dict) or not isinstance(peta.get("locs"), dict):
        return [f"{peta_path} harus berupa objek JSON dengan field 'locs' bertipe objek."], {}

    locs = peta["locs"]
    seen = {}
    summary = defaultdict(lambda: {"formasi": 0, "kuota": 0, "tanpa_peta": 0})

    for idx, row in enumerate(data):
        if not isinstance(row, dict):
            errors.append(f"Baris {idx}: entri harus berupa objek JSON.")
            continue

        row_label = f"Baris {idx} (k={row.get('k', '?')!r}, ref={row.get('ref', '?')!r})"

        # 1. Cek field wajib & tipe data
        missing = [field for field in ALL_REQUIRED_FIELDS if field not in row]
        if missing:
            errors.append(f"{row_label}: field wajib hilang: {', '.join(missing)}")
            continue

        bad_type = False
        for field in REQUIRED_STR_FIELDS:
            if not isinstance(row[field], str):
                errors.append(f"{row_label}: field '{field}' harus string, bukan {type(row[field]).__name__}")
                bad_type = True
        for field in NONEMPTY_STR_FIELDS:
            if isinstance(row[field], str) and not row[field].strip():
                errors.append(f"{row_label}: field '{field}' tidak boleh kosong")
                bad_type = True

        for field in REQUIRED_INT_FIELDS:
            if not is_non_neg_int(row[field]):
                errors.append(
                    f"{row_label}: field '{field}' harus bilangan bulat >= 0, dapat {row[field]!r}"
                )
                bad_type = True

        if is_non_neg_int(row["s"]) and row["s"] not in (0, 1):
            errors.append(f"{row_label}: field 's' harus 0 atau 1, dapat {row['s']!r}")
            bad_type = True

        if "g" in row and not isinstance(row["g"], str):
            errors.append(f"{row_label}: field opsional 'g' harus string")
            bad_type = True

        if "v" in row and row["v"] not in ALLOWED_V:
            errors.append(f"{row_label}: field opsional 'v' harus salah satu dari {', '.join(ALLOWED_V)}, dapat {row['v']!r}")
            bad_type = True

        if "q" in row and not isinstance(row["q"], str):
            errors.append(f"{row_label}: field opsional 'q' harus string")
            bad_type = True

        if isinstance(row["k"], str) and row["k"] not in ALLOWED_K:
            errors.append(
                f"{row_label}: nilai 'k' tidak dikenal ({row['k']!r}); harus salah satu dari {', '.join(ALLOWED_K)}"
            )
            bad_type = True

        if bad_type:
            continue

        # Akumulasi ringkasan per kementerian
        k = row["k"]
        kuota = row["a"] + row["l"] + row["d"] + row["p"]
        summary[k]["formasi"] += 1
        summary[k]["kuota"] += kuota
        if not row["x"]:
            summary[k]["tanpa_peta"] += 1

        # 2. Cek referensi x di peta.json
        if row["x"] and row["x"] not in locs:
            errors.append(f"{row_label}: lokasi x='{row['x']}' tidak ditemukan di peta.json")

        # 3. Cek duplikat k + n + j + u (untuk n == 0 cek k + j + u + ref)
        if row["n"] == 0:
            dup_key = (row["k"], row["j"], row["u"], row["ref"])
        else:
            dup_key = (row["k"], row["n"], row["j"], row["u"])

        if dup_key in seen:
            prev_idx, prev_ref = seen[dup_key]
            errors.append(
                f"{row_label}: kombinasi ganda dengan baris {prev_idx} (ref={prev_ref!r}): {dup_key}"
            )
        else:
            seen[dup_key] = (idx, row["ref"])

        # 4. Cek total kuota > 0
        if kuota == 0:
            errors.append(f"{row_label}: total kuota (a+l+d+p) sama dengan 0")

    return errors, dict(summary)


def print_summary(summary):
    print("Ringkasan per kementerian:")
    print(f"{'Kementerian':<15} {'Formasi':>10} {'Total Kuota':>13} {'Tanpa Peta':>12}")
    print("-" * 54)
    tot_f = tot_q = tot_m = 0
    for k in sorted(summary):
        s = summary[k]
        tot_f += s["formasi"]
        tot_q += s["kuota"]
        tot_m += s["tanpa_peta"]
        print(f"{k:<15} {s['formasi']:>10} {s['kuota']:>13} {s['tanpa_peta']:>12}")
    print("-" * 54)
    print(f"{'TOTAL':<15} {tot_f:>10} {tot_q:>13} {tot_m:>12}")


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Validasi data formasi dan peta CPNS.")
    parser.add_argument("--data", type=Path, default=root / "data" / "data.json", help="Path ke data.json")
    parser.add_argument("--peta", type=Path, default=root / "data" / "peta.json", help="Path ke peta.json")
    args = parser.parse_args()

    errors, summary = validate(args.data, args.peta)
    if summary:
        print_summary(summary)
        print()

    if errors:
        print(f"VALIDASI GAGAL ({len(errors)} masalah ditemukan):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    print("VALIDASI BERHASIL: semua data valid.")
    sys.exit(0)


if __name__ == "__main__":
    main()
