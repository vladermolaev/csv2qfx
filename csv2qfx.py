#!/usr/bin/env python3
import csv
import argparse
import os
from datetime import datetime, UTC
import sys

def parse_amount(raw):
    try:
        amt = float(raw)
    except ValueError:
        raise ValueError(f"Invalid amount: {raw!r}")
    return amt


def convert_csv_to_qfx(csv_path, force=False):
    # Compute output path
    base, _ = os.path.splitext(csv_path)
    qfx_path = base + ".qfx"

    # Check for overwrite
    if os.path.exists(qfx_path) and not force:
        print(f"ERROR: Output file '{qfx_path}' already exists. Use --force to overwrite.", file=sys.stderr)
        return 1

    transactions = []

    try:
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for line_number, row in enumerate(reader, start=2):
                try:
                    date_str = row["Posted Date"]
                    ref = row["Reference Number"]
                    payee = row["Payee"]
                    amount = parse_amount(row["Amount"])
                except KeyError as e:
                    print(f"ERROR: Missing column on line {line_number}: {e}", file=sys.stderr)
                    return 1
                except Exception as e:
                    print(f"ERROR parsing line {line_number}: {e}", file=sys.stderr)
                    return 1

                try:
                    dt = datetime.strptime(date_str, "%m/%d/%Y")
                    ofx_date = dt.strftime("%Y%m%d")
                except Exception:
                    print(f"ERROR: Invalid date '{date_str}' on line {line_number}", file=sys.stderr)
                    return 1

                ttype = "DEBIT" if amount < 0 else "CREDIT"

                transactions.append({
                    "DTPOSTED": ofx_date,
                    "TRNAMT": f"{amount:.2f}",
                    "FITID": ref,
                    "NAME": payee[:32],
                    "TYPE": ttype,
                })

    except FileNotFoundError:
        print(f"ERROR: CSV file '{csv_path}' not found.", file=sys.stderr)
        return 1

    # Write QFX
    try:
        with open(qfx_path, "w", encoding="utf-8") as out:
            now = datetime.now(UTC).strftime("%Y%m%d%H%M%S")

            out.write(
                "OFXHEADER:100\n"
                "DATA:OFXSGML\n"
                "VERSION:102\n"
                "SECURITY:NONE\n"
                "ENCODING:UTF-8\n"
                "CHARSET:1252\n"
                "COMPRESSION:NONE\n"
                "OLDFILEUID:NONE\n"
                "NEWFILEUID:NONE\n\n"
            )

            out.write("<OFX>\n")
            out.write("  <BANKMSGSRSV1>\n")
            out.write("    <STMTTRNRS>\n")
            out.write("      <TRNUID>1</TRNUID>\n")
            out.write("      <STATUS>\n")
            out.write("        <CODE>0</CODE>\n")
            out.write("        <SEVERITY>INFO</SEVERITY>\n")
            out.write("      </STATUS>\n")
            out.write("      <STMTRS>\n")
            out.write("        <CURDEF>USD</CURDEF>\n")
            out.write("        <BANKTRANLIST>\n")

            for t in transactions:
                out.write("          <STMTTRN>\n")
                out.write(f"            <TRNTYPE>{t['TYPE']}</TRNTYPE>\n")
                out.write(f"            <DTPOSTED>{t['DTPOSTED']}</DTPOSTED>\n")
                out.write(f"            <TRNAMT>{t['TRNAMT']}</TRNAMT>\n")
                out.write(f"            <FITID>{t['FITID']}</FITID>\n")
                out.write(f"            <NAME>{t['NAME']}</NAME>\n")
                out.write("          </STMTTRN>\n")

            out.write("        </BANKTRANLIST>\n")
            out.write("      </STMTRS>\n")
            out.write("    </STMTTRNRS>\n")
            out.write("  </BANKMSGSRSV1>\n")
            out.write("</OFX>\n")

    except Exception as e:
        print(f"ERROR writing QFX file '{qfx_path}': {e}", file=sys.stderr)
        return 1

    print(f"SUCCESS: Converted {len(transactions)} transactions → '{qfx_path}'")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Convert credit card CSV to QFX 2.0")
    ap.add_argument("csv_file", help="Input CSV file")
    ap.add_argument("--force", "-f", action="store_true", help="Overwrite existing .qfx output")
    args = ap.parse_args()

    status = convert_csv_to_qfx(args.csv_file, args.force)
    sys.exit(status)


if __name__ == "__main__":
    main()

