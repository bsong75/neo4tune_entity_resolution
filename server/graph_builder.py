"""Ingest records into Neo4j and create shared attribute nodes for entity resolution.

Each source record becomes a :RawRecord node. Identifying attributes (phone, email,
SSN, address, DOB) become shared nodes via MERGE — so two records with the same phone
point to the SAME :Phone node, naturally connecting them in the graph.
"""

import logging
import csv
import json
import io
import re
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

TARGET_FIELDS = [
    'source_id', 'source_system', 'first_name', 'last_name',
    'dob', 'ssn', 'phone', 'email', 'address',
]

_indexes_created = False


def ensure_indexes(driver):
    """Create indexes and constraints for entity resolution."""
    global _indexes_created
    if _indexes_created:
        return

    with driver.session() as session:
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Phone) REQUIRE p.number IS UNIQUE").consume()
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (e:Email) REQUIRE e.address IS UNIQUE").consume()
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (d:DOB) REQUIRE d.date IS UNIQUE").consume()
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (s:SSN) REQUIRE s.number IS UNIQUE").consume()
        session.run("CREATE INDEX IF NOT EXISTS FOR (r:RawRecord) ON (r.source_id)").consume()
        session.run("CREATE INDEX IF NOT EXISTS FOR (r:RawRecord) ON (r.last_name)").consume()
        session.run("CREATE INDEX IF NOT EXISTS FOR (re:ResolvedEntity) ON (re.entity_id)").consume()

    _indexes_created = True
    logger.info("Neo4j indexes ensured")


def ingest_records(driver, records):
    """Ingest a list of record dicts into Neo4j.

    For each record:
    1. CREATE a :RawRecord node with all person fields
    2. MERGE shared attribute nodes (:Phone, :Email, :Address, :DOB, :SSN)
    3. MERGE relationships from RawRecord to shared attribute nodes

    Returns: {records_created, attributes_linked}
    """
    ensure_indexes(driver)
    now = datetime.now(timezone.utc).isoformat()
    records_created = 0
    attributes_linked = 0

    with driver.session() as session:
        for rec in records:
            source_id = str(rec.get('source_id', '')).strip()
            first_name = rec.get('first_name', '').strip()
            last_name = rec.get('last_name', '').strip()

            result = session.run("""
                CREATE (r:RawRecord {
                    source_id: $source_id,
                    source_system: $source_system,
                    first_name: $first_name,
                    last_name: $last_name,
                    dob: $dob,
                    ssn: $ssn,
                    phone: $phone,
                    email: $email,
                    address: $address,
                    created_at: $now
                })
                RETURN elementId(r) AS rid
            """, source_id=source_id,
                 source_system=rec.get('source_system', '').strip(),
                 first_name=first_name,
                 last_name=last_name,
                 dob=rec.get('dob', '').strip(),
                 ssn=rec.get('ssn', '').strip(),
                 phone=rec.get('phone', '').strip(),
                 email=rec.get('email', '').strip(),
                 address=rec.get('address', '').strip(),
                 now=now)
            rid = result.single()['rid']
            records_created += 1

            # MERGE shared attribute nodes and link them
            phone = re.sub(r'\D', '', rec.get('phone', ''))
            if phone:
                session.run("""
                    MATCH (r:RawRecord) WHERE elementId(r) = $rid
                    MERGE (p:Phone {number: $phone})
                    MERGE (r)-[:HAS_PHONE]->(p)
                """, rid=rid, phone=phone).consume()
                attributes_linked += 1

            email = rec.get('email', '').strip().lower()
            if email:
                session.run("""
                    MATCH (r:RawRecord) WHERE elementId(r) = $rid
                    MERGE (e:Email {address: $email})
                    MERGE (r)-[:HAS_EMAIL]->(e)
                """, rid=rid, email=email).consume()
                attributes_linked += 1

            address = rec.get('address', '').strip().upper()
            if address:
                session.run("""
                    MATCH (r:RawRecord) WHERE elementId(r) = $rid
                    MERGE (a:Address {value: $address})
                    MERGE (r)-[:HAS_ADDRESS]->(a)
                """, rid=rid, address=address).consume()
                attributes_linked += 1

            dob = rec.get('dob', '').strip()
            if dob:
                session.run("""
                    MATCH (r:RawRecord) WHERE elementId(r) = $rid
                    MERGE (d:DOB {date: $dob})
                    MERGE (r)-[:HAS_DOB]->(d)
                """, rid=rid, dob=dob).consume()
                attributes_linked += 1

            ssn = rec.get('ssn', '').strip()
            if ssn:
                session.run("""
                    MATCH (r:RawRecord) WHERE elementId(r) = $rid
                    MERGE (s:SSN {number: $ssn})
                    MERGE (r)-[:HAS_SSN]->(s)
                """, rid=rid, ssn=ssn).consume()
                attributes_linked += 1

    logger.info("Ingested %d records, linked %d attributes", records_created, attributes_linked)
    return {'records_created': records_created, 'attributes_linked': attributes_linked}


def parse_csv(file_content):
    """Parse CSV string into list of dicts."""
    reader = csv.DictReader(io.StringIO(file_content))
    return [row for row in reader]


def parse_json(file_content):
    """Parse JSON string into list of dicts."""
    data = json.loads(file_content)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and 'records' in data:
        return data['records']
    return [data]


def parse_xlsx(file_bytes):
    """Parse Excel .xlsx bytes into list of dicts."""
    from openpyxl import load_workbook
    wb = load_workbook(filename=io.BytesIO(file_bytes), read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h).strip() if h else f"column_{i}" for i, h in enumerate(rows[0])]
    records = []
    for row in rows[1:]:
        record = {}
        for i, val in enumerate(row):
            if i < len(headers):
                record[headers[i]] = str(val).strip() if val is not None else ''
        records.append(record)
    return records


def extract_preview(records, max_rows=5):
    """Return column names and up to max_rows of sample data from parsed records."""
    if not records:
        return [], []
    columns = list(records[0].keys())
    preview = records[:max_rows]
    return columns, preview


def clear_all(driver):
    """Delete all nodes and relationships."""
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n").consume()
    logger.info("Database cleared")
