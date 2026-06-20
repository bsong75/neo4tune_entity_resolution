"""Three-phase entity resolution algorithm.

Phase 1 - Deterministic matching:
  Find RawRecords that share attribute nodes (Phone, Email, SSN, Address, DOB).
  Create MATCHES edges with score=1.0 and method='exact_<attribute>'.

Phase 2 - Fuzzy name matching:
  For record pairs sharing at least one attribute node but not yet linked,
  compare names using Jaro-Winkler similarity.
  Create MATCHES edges where score >= threshold (default 0.85).

Phase 3 - Connected components:
  Find connected components among RawRecords via MATCHES edges using BFS.
  Create one :ResolvedEntity per multi-record component.
  Link all component members via RESOLVED_TO.
"""

import logging
from jellyfish import jaro_winkler_similarity

logger = logging.getLogger(__name__)


def run_resolution(driver, config):
    """Run the three-phase entity resolution algorithm.

    Args:
        driver: Neo4j driver
        config: dict with optional keys:
            - name_threshold (float): Jaro-Winkler threshold (default 0.85)

    Returns: dict with resolution statistics
    """
    name_threshold = config.get('name_threshold', 0.85)

    stats = {
        'exact_matches': 0,
        'fuzzy_matches': 0,
        'entities_created': 0,
        'records_resolved': 0,
    }

    with driver.session() as session:
        # Clean previous resolution results
        session.run("MATCH ()-[r:MATCHES]->() DELETE r").consume()
        session.run("MATCH (re:ResolvedEntity) DETACH DELETE re").consume()

        # Phase 1: Exact attribute matching
        for attr_label, rel_type in [
            ('Phone', 'HAS_PHONE'),
            ('Email', 'HAS_EMAIL'),
            ('SSN', 'HAS_SSN'),
            ('Address', 'HAS_ADDRESS'),
            ('DOB', 'HAS_DOB'),
        ]:
            result = session.run(f"""
                MATCH (r1:RawRecord)-[:{rel_type}]->(attr:{attr_label})<-[:{rel_type}]-(r2:RawRecord)
                WHERE elementId(r1) < elementId(r2)
                  AND NOT EXISTS {{ MATCH (r1)-[:MATCHES]-(r2) }}
                MERGE (r1)-[m:MATCHES]->(r2)
                ON CREATE SET m.score = 1.0, m.method = $method
                RETURN count(m) AS cnt
            """, method=f'exact_{attr_label.lower()}')
            cnt = result.single()['cnt']
            stats['exact_matches'] += cnt
            logger.info("Phase 1 - %s: %d exact matches", attr_label, cnt)

        # Phase 2: Fuzzy name matching
        # Get pairs sharing at least one attribute but no MATCHES edge yet
        pairs = session.run("""
            MATCH (r1:RawRecord)-[:HAS_PHONE|HAS_EMAIL|HAS_SSN|HAS_ADDRESS|HAS_DOB]->()
                  <-[:HAS_PHONE|HAS_EMAIL|HAS_SSN|HAS_ADDRESS|HAS_DOB]-(r2:RawRecord)
            WHERE elementId(r1) < elementId(r2)
              AND NOT EXISTS { MATCH (r1)-[:MATCHES]-(r2) }
            RETURN DISTINCT elementId(r1) AS id1, r1.first_name AS fn1, r1.last_name AS ln1,
                            elementId(r2) AS id2, r2.first_name AS fn2, r2.last_name AS ln2
        """)

        fuzzy_batch = []
        for record in pairs:
            fn1 = (record['fn1'] or '').lower()
            fn2 = (record['fn2'] or '').lower()
            ln1 = (record['ln1'] or '').lower()
            ln2 = (record['ln2'] or '').lower()

            name1 = f"{fn1} {ln1}"
            name2 = f"{fn2} {ln2}"
            score = jaro_winkler_similarity(name1, name2)

            if score >= name_threshold:
                fuzzy_batch.append({
                    'id1': record['id1'],
                    'id2': record['id2'],
                    'score': round(score, 4),
                })

        if fuzzy_batch:
            session.run("""
                UNWIND $items AS item
                MATCH (r1:RawRecord) WHERE elementId(r1) = item.id1
                MATCH (r2:RawRecord) WHERE elementId(r2) = item.id2
                MERGE (r1)-[m:MATCHES]->(r2)
                ON CREATE SET m.score = item.score, m.method = 'fuzzy_name'
            """, items=fuzzy_batch).consume()
            stats['fuzzy_matches'] = len(fuzzy_batch)
            logger.info("Phase 2 - Fuzzy name: %d matches", len(fuzzy_batch))

        # Phase 3: Connected components via BFS
        all_records = session.run("MATCH (r:RawRecord) RETURN elementId(r) AS rid")
        all_ids = [rec['rid'] for rec in all_records]

        matches_result = session.run("""
            MATCH (r1:RawRecord)-[:MATCHES]-(r2:RawRecord)
            RETURN DISTINCT elementId(r1) AS id1, elementId(r2) AS id2
        """)

        adj = {}
        for rec in matches_result:
            adj.setdefault(rec['id1'], set()).add(rec['id2'])
            adj.setdefault(rec['id2'], set()).add(rec['id1'])

        # BFS to find connected components
        visited = set()
        components = []
        for rid in all_ids:
            if rid in visited:
                continue
            component = []
            queue = [rid]
            while queue:
                current = queue.pop(0)
                if current in visited:
                    continue
                visited.add(current)
                component.append(current)
                for neighbor in adj.get(current, []):
                    if neighbor not in visited:
                        queue.append(neighbor)
            if len(component) > 1:
                components.append(component)

        # Create ResolvedEntity for each component
        for i, component in enumerate(components):
            entity_id = f"entity_{i + 1}"
            session.run("""
                CREATE (re:ResolvedEntity {entity_id: $entity_id, member_count: $count, created_at: datetime()})
                WITH re
                UNWIND $member_ids AS mid
                MATCH (r:RawRecord) WHERE elementId(r) = mid
                CREATE (r)-[:RESOLVED_TO]->(re)
            """, entity_id=entity_id, count=len(component), member_ids=component).consume()
            stats['entities_created'] += 1
            stats['records_resolved'] += len(component)

        logger.info("Phase 3 - Created %d entities from %d records",
                    stats['entities_created'], stats['records_resolved'])

    return stats


def get_stats(driver):
    """Get resolution statistics."""
    with driver.session() as session:
        result = session.run("""
            CALL { MATCH (r:RawRecord) RETURN count(r) AS total_records }
            CALL { MATCH (re:ResolvedEntity) RETURN count(re) AS total_entities }
            CALL { MATCH (:RawRecord)-[:RESOLVED_TO]->() RETURN count(*) AS resolved_records }
            CALL { MATCH ()-[m:MATCHES]->() RETURN count(m) AS total_matches }
            RETURN total_records, total_entities, resolved_records, total_matches
        """)
        row = result.single()
        total = row['total_records']
        return {
            'total_records': total,
            'total_entities': row['total_entities'],
            'resolved_records': row['resolved_records'],
            'unresolved_records': total - row['resolved_records'],
            'total_matches': row['total_matches'],
            'resolution_rate': round(row['resolved_records'] / max(total, 1) * 100, 1),
        }
