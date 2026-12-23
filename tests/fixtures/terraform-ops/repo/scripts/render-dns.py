"""Write dns/generated.tf from dns/records.yaml (flat `name: target` lines)."""

from pathlib import Path

DNS = Path(__file__).parent.parent / "dns"


def main() -> None:
    lines = (DNS / "records.yaml").read_text().splitlines()
    records = sorted(line.split(": ", 1) for line in lines if line.strip())
    body = "".join(f'    "{name}" = "{target}"\n' for name, target in records)
    (DNS / "generated.tf").write_text(
        "# Written by scripts/render-dns.py. Do not edit.\n"
        "locals {\n  dns_records = {\n" + body + "  }\n}\n"
    )


if __name__ == "__main__":
    main()
