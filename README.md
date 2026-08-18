# Bare Act Explorer

Offline search of Indian bare acts. Download once (or use built-in samples), then instant keyword → section search. No internet needed after init.

## Why this exists

India Code has the acts, but searching PDFs is slow. This gives you `grep`-speed search across CrPC, CPC, IPC, Evidence, Contract, Limitation, Specific Relief, Transfer of Property, Registration, Negotiable Instruments — offline.

## Install

```bash
# No external dependencies (stdlib only)
```

## Usage

```bash
# Initialize with sample acts (CrPC, CPC, IPC, Limitation, etc.)
python bare_act.py --init

# Search all acts for a keyword
python bare_act.py --search "bail"

# Search only CrPC
python bare_act.py --search "bail" --act crpc

# Show full section
python bare_act.py --section crpc 154

# List available acts
python bare_act.py --list

# JSON output
python bare_act.py --search "injunction" --json
```

## Sample Acts Included

| ID | Act |
|---|---|
| `crpc` | Code of Criminal Procedure, 1973 |
| `cpc` | Code of Civil Procedure, 1908 |
| `ipc` | Indian Penal Code, 1860 |
| `evidence` | Indian Evidence Act, 1872 |
| `contract` | Indian Contract Act, 1872 |
| `limitation` | Limitation Act, 1963 |
| `specific_relief` | Specific Relief Act, 1963 |
| `transfer_property` | Transfer of Property Act, 1882 |
| `registration` | Registration Act, 1908 |
| `negotiable_instruments` | Negotiable Instruments Act, 1881 |

*Note: Sample sections are a subset. For full acts, the tool supports loading from a local data directory (planned).*

## Output

```
[crpc] s.437 — When bail may be taken in case of non-bailable offence
[crpc] s.438 — Direction for grant of bail to person apprehending arrest
[crpc] s.439 — Special powers of High Court or Court of Session regarding bail
```

Or `--json` for structured data.

## License

MIT — free for any use, including commercial.