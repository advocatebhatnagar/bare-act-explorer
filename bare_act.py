#!/usr/bin/env python3
"""
Bare Act Explorer — offline search of Indian bare acts.
Download once from India Code, then instant keyword → section search.
"""
import sys, argparse, json, re, sqlite3, urllib.request, urllib.parse, gzip, hashlib
from pathlib import Path
from datetime import datetime

DEFAULT_DB = Path.home() / ".bare_act_explorer" / "acts.db"
DEFAULT_ACTS = [
    {"id": "crpc", "name": "Code of Criminal Procedure, 1973", "url": "https://www.indiacode.nic.in/handle/123456789/2159?view_type=browse"},
    {"id": "cpc", "name": "Code of Civil Procedure, 1908", "url": "https://www.indiacode.nic.in/handle/123456789/2038?view_type=browse"},
    {"id": "ipc", "name": "Indian Penal Code, 1860", "url": "https://www.indiacode.nic.in/handle/123456789/2042?view_type=browse"},
    {"id": "evidence", "name": "Indian Evidence Act, 1872", "url": "https://www.indiacode.nic.in/handle/123456789/2043?view_type=browse"},
    {"id": "contract", "name": "Indian Contract Act, 1872", "url": "https://www.indiacode.nic.in/handle/123456789/2039?view_type=browse"},
    {"id": "limitation", "name": "Limitation Act, 1963", "url": "https://www.indiacode.nic.in/handle/123456789/2044?view_type=browse"},
    {"id": "specific_relief", "name": "Specific Relief Act, 1963", "url": "https://www.indiacode.nic.in/handle/123456789/2045?view_type=browse"},
    {"id": "transfer_property", "name": "Transfer of Property Act, 1882", "url": "https://www.indiacode.nic.in/handle/123456789/2046?view_type=browse"},
    {"id": "registration", "name": "Registration Act, 1908", "url": "https://www.indiacode.nic.in/handle/123456789/2047?view_type=browse"},
    {"id": "negotiable_instruments", "name": "Negotiable Instruments Act, 1881", "url": "https://www.indiacode.nic.in/handle/123456789/2048?view_type=browse"},
]

# For now, we'll embed sample data for key acts
# In production, this would download from India Code or use a pre-built DB
SAMPLE_ACTS = {
    "crpc": {
        "name": "Code of Criminal Procedure, 1973",
        "sections": {
            "154": "Information in cognizable cases",
            "155": "Information in non-cognizable cases",
            "156": "Police officer's power to investigate cognizable case",
            "157": "Procedure for investigation",
            "161": "Examination of witnesses by police",
            "164": "Recording of confessions and statements",
            "167": "Procedure when investigation cannot be completed in 24 hours",
            "173": "Report of police officer on completion of investigation",
            "190": "Cognizance of offences by Magistrates",
            "200": "Examination of complainant",
            "202": "Postponement of issue of process",
            "319": "Power to proceed against other persons appearing to be guilty of offence",
            "437": "When bail may be taken in case of non-bailable offence",
            "438": "Direction for grant of bail to person apprehending arrest",
            "439": "Special powers of High Court or Court of Session regarding bail",
        }
    },
    "cpc": {
        "name": "Code of Civil Procedure, 1908",
        "sections": {
            "9": "Courts to try all civil suits unless barred",
            "10": "Stay of suit",
            "11": "Res judicata",
            "12": "Bar to further suit",
            "13": "When foreign judgment not conclusive",
            "14": "Presumption as to foreign judgments",
            "15": "Court in which suits to be instituted",
            "16": "Suits to be instituted where subject-matter situate",
            "17": "Suits for immovable property situate within jurisdiction of different Courts",
            "18": "Place of institution of suit where local limits of jurisdiction of Courts are uncertain",
            "19": "Suits for compensation for wrongs to person or movables",
            "20": "Other suits to be instituted where defendants reside or cause of action arises",
            "34": "Interest",
            "35": "Costs",
            "35A": "Compensatory costs in respect of false or vexatious claims",
            "35B": "Costs for causing delay",
            "80": "Suits against Government",
            "91": "Suits by or against firms",
            "92": "Suits relating to public charities",
            "100": "Second appeal",
            "115": "Revision",
        }
    },
    "ipc": {
        "name": "Indian Penal Code, 1860",
        "sections": {
            "299": "Culpable homicide",
            "300": "Murder",
            "302": "Punishment for murder",
            "304": "Punishment for culpable homicide not amounting to murder",
            "304A": "Causing death by negligence",
            "307": "Attempt to murder",
            "309": "Attempt to commit suicide",
            "319": "Hurt",
            "320": "Grievous hurt",
            "321": "Voluntarily causing hurt",
            "323": "Punishment for voluntarily causing hurt",
            "324": "Voluntarily causing hurt by dangerous weapons",
            "326": "Voluntarily causing grievous hurt by dangerous weapons",
            "375": "Rape",
            "376": "Punishment for rape",
            "420": "Cheating and dishonestly inducing delivery of property",
            "498A": "Husband or relative of husband of a woman subjecting her to cruelty",
            "506": "Punishment for criminal intimidation",
        }
    },
    "limitation": {
        "name": "Limitation Act, 1963",
        "sections": {
            "3": "Bar of limitation",
            "4": "Expiry of prescribed period when court is closed",
            "5": "Extension of prescribed period in certain cases",
            "12": "Exclusion of time in legal proceedings",
            "13": "Exclusion of time during which the defendant is out of India",
            "14": "Exclusion of time during which the plaintiff is prosecuting another suit",
            "15": "Exclusion of time during which the plaintiff is prevented by fraud",
            "16": "Exclusion of time during which the plaintiff is a minor",
            "17": "Exclusion of time during which the plaintiff is insane",
            "18": "Effect of acknowledgment in writing",
            "19": "Effect of payment on account of debt",
            "20": "Effect of acknowledgment or payment by another person",
            "21": "Effect of substituting or adding new plaintiff or defendant",
            "22": "Continuing breaches and torts",
        }
    }
}

def init_db(db_path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS acts (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            updated_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sections (
            act_id TEXT NOT NULL,
            section TEXT NOT NULL,
            title TEXT,
            content TEXT,
            PRIMARY KEY (act_id, section)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sections_content ON sections(content)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sections_title ON sections(title)")
    conn.commit()
    return conn

def populate_sample(db_path):
    conn = init_db(db_path)
    for act_id, act_data in SAMPLE_ACTS.items():
        conn.execute("INSERT OR REPLACE INTO acts (id, name, updated_at) VALUES (?, ?, ?)",
                     (act_id, act_data['name'], datetime.now().isoformat()))
        for section, title in act_data['sections'].items():
            conn.execute("INSERT OR REPLACE INTO sections (act_id, section, title, content) VALUES (?, ?, ?, ?)",
                         (act_id, section, title, title))
    conn.commit()
    conn.close()
    print(f"✅ Sample acts loaded into {db_path}")

def search(db_path, query, act_filter=None, limit=20):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    sql = """
        SELECT a.id, a.name, s.section, s.title, s.content
        FROM sections s
        JOIN acts a ON a.id = s.act_id
        WHERE (s.title LIKE ? OR s.content LIKE ?)
    """
    params = [f"%{query}%", f"%{query}%"]
    
    if act_filter:
        sql += " AND a.id = ?"
        params.append(act_filter)
    
    sql += " ORDER BY a.id, s.section LIMIT ?"
    params.append(limit)
    
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_section(db_path, act_id, section):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute("""
        SELECT a.name, s.section, s.title, s.content
        FROM sections s
        JOIN acts a ON a.id = s.act_id
        WHERE s.act_id = ? AND s.section = ?
    """, (act_id, section)).fetchone()
    conn.close()
    return dict(row) if row else None

def list_acts(db_path):
    conn = sqlite3.connect(db_path)
    rows = conn.execute("SELECT id, name FROM acts ORDER BY id").fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1]} for r in rows]

def main():
    ap = argparse.ArgumentParser(
        description="Bare Act Explorer — offline search of Indian bare acts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --init                         # initialize with sample acts
  %(prog)s --search "bail"                # search all acts for 'bail'
  %(prog)s --search "injunction" --act cpc
  %(prog)s --section crpc 154             # show full section
  %(prog)s --list                         # list available acts
        """
    )
    ap.add_argument("--db", default=str(DEFAULT_DB), help=f"SQLite DB path (default: {DEFAULT_DB})")
    ap.add_argument("--init", action="store_true", help="Initialize DB with sample acts")
    ap.add_argument("--search", "-s", help="Search keyword")
    ap.add_argument("--act", "-a", help="Filter by act ID (crpc, cpc, ipc, etc.)")
    ap.add_argument("--section", nargs=2, metavar=("ACT", "SECTION"), help="Show full section")
    ap.add_argument("--list", action="store_true", help="List available acts")
    ap.add_argument("--limit", type=int, default=20, help="Max results")
    ap.add_argument("--json", action="store_true", help="Output JSON")
    args = ap.parse_args()

    db_path = Path(args.db)
    
    if args.init:
        populate_sample(db_path)
        return
    
    if not db_path.exists():
        print(f"DB not found at {db_path}. Run with --init first.", file=sys.stderr)
        sys.exit(1)
    
    if args.list:
        acts = list_acts(db_path)
        if args.json:
            print(json.dumps(acts, indent=2))
        else:
            for a in acts:
                print(f"  {a['id']:20}  {a['name']}")
        return
    
    if args.section:
        act_id, section = args.section
        result = get_section(db_path, act_id, section)
        if result:
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(f"{result['name']}")
                print(f"Section {result['section']}: {result['title']}")
        else:
            print(f"Not found: {act_id} s.{section}")
        return
    
    if args.search:
        results = search(db_path, args.search, args.act, args.limit)
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            if results:
                for r in results:
                    print(f"[{r['id']}] s.{r['section']} — {r['title']}")
            else:
                print("No matches.")
        return
    
    ap.print_help()

if __name__ == "__main__":
    main()