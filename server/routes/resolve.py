import io
from flask import Blueprint, request, jsonify, Response
from openpyxl import Workbook
from db_client import get_driver
from resolver import run_resolution, get_stats

resolve_bp = Blueprint('resolve', __name__)


@resolve_bp.route('/resolve/run', methods=['POST'])
def resolve():
    """Run entity resolution.
    ---
    tags:
      - Resolution
    parameters:
      - name: body
        in: body
        schema:
          type: object
          properties:
            name_threshold:
              type: number
              default: 0.85
              description: Jaro-Winkler similarity threshold for fuzzy name matching
    responses:
      200:
        description: Resolution results with match counts
    """
    config = request.get_json() or {}
    driver = get_driver()
    result = run_resolution(driver, config)
    return jsonify(result)


@resolve_bp.route('/resolve/stats')
def stats():
    """Get resolution statistics.
    ---
    tags:
      - Resolution
    responses:
      200:
        description: Resolution statistics
    """
    driver = get_driver()
    return jsonify(get_stats(driver))


@resolve_bp.route('/resolve/export')
def export_excel():
    """Export resolved entities as Excel with two sheets.
    ---
    tags:
      - Resolution
    produces:
      - application/vnd.openxmlformats-officedocument.spreadsheetml.sheet
    responses:
      200:
        description: Excel file with All Records and Resolved Entities sheets
    """
    driver = get_driver()
    with driver.session() as session:
        # Sheet 1: All records with entity assignments
        result = session.run("""
            MATCH (r:RawRecord)
            OPTIONAL MATCH (r)-[:RESOLVED_TO]->(re:ResolvedEntity)
            RETURN r.source_id AS source_id,
                   r.source_system AS source_system,
                   r.first_name AS first_name,
                   r.last_name AS last_name,
                   r.dob AS dob,
                   r.ssn AS ssn,
                   r.phone AS phone,
                   r.email AS email,
                   r.address AS address,
                   re.entity_id AS resolved_entity_id,
                   re.member_count AS entity_member_count
            ORDER BY re.entity_id, r.source_system
        """)
        all_rows = [record.data() for record in result]

    if not all_rows:
        return jsonify({'error': 'No records found'}), 404

    # Sheet 2: Build golden records by merging fields per entity
    entities = {}
    for row in all_rows:
        eid = row.get('resolved_entity_id')
        if not eid:
            continue
        if eid not in entities:
            entities[eid] = {
                'entity_id': eid,
                'member_count': row.get('entity_member_count'),
                'first_name': None, 'last_name': None, 'dob': None,
                'ssn': None, 'phone': None, 'email': None, 'address': None,
                'source_systems': [],
            }
        e = entities[eid]
        for field in ['first_name', 'last_name', 'dob', 'ssn', 'phone', 'email', 'address']:
            if e[field] is None and row.get(field):
                e[field] = row[field]
        e['source_systems'].append(row.get('source_system', ''))
    entity_rows = []
    for e in entities.values():
        e['source_systems'] = ', '.join(e['source_systems'])
        entity_rows.append(e)
    entity_rows.sort(key=lambda x: x['entity_id'])

    # Build Excel workbook
    wb = Workbook()

    # Sheet 1: All Records
    ws1 = wb.active
    ws1.title = 'All Records'
    headers1 = list(all_rows[0].keys())
    ws1.append(headers1)
    for row in all_rows:
        ws1.append([row.get(h) for h in headers1])

    # Sheet 2: Resolved Entities
    ws2 = wb.create_sheet('Resolved Entities')
    if entity_rows:
        headers2 = list(entity_rows[0].keys())
        ws2.append(headers2)
        for row in entity_rows:
            ws2.append([row.get(h) for h in headers2])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return Response(
        output.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={'Content-Disposition': 'attachment; filename=resolved_entities.xlsx'},
    )
