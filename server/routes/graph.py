from flask import Blueprint, jsonify, request
from db_client import get_driver

graph_bp = Blueprint('graph', __name__)

NODE_COLORS = {
    'RawRecord': '#4CAF50',
    'Phone': '#2196F3',
    'Email': '#FF9800',
    'Address': '#9C27B0',
    'DOB': '#00BCD4',
    'SSN': '#F44336',
    'ResolvedEntity': '#FFD700',
}

NODE_SIZES = {
    'ResolvedEntity': 14,
    'RawRecord': 10,
    'Phone': 6,
    'Email': 6,
    'Address': 6,
    'DOB': 6,
    'SSN': 6,
}


def node_to_dict(node):
    """Convert a Neo4j node to a dict for react-force-graph."""
    labels = list(node.labels)
    label = labels[0] if labels else 'Unknown'
    props = {}
    for key, val in dict(node).items():
        if key == 'created_at':
            continue
        if hasattr(val, 'isoformat'):
            props[key] = val.isoformat()
        else:
            props[key] = val
    return {
        'id': node.element_id,
        'label': label,
        'properties': props,
        'color': NODE_COLORS.get(label, '#999999'),
        'val': NODE_SIZES.get(label, 6),
    }


def run_and_collect(session, cypher, **params):
    """Run Cypher and return {nodes, links}."""
    nodes_map = {}
    links = []
    result = session.run(cypher, **params)
    for record in result:
        n = record.get('n')
        r = record.get('r')
        m = record.get('m')
        if n is not None:
            nodes_map[n.element_id] = node_to_dict(n)
        if m is not None:
            nodes_map[m.element_id] = node_to_dict(m)
        if r is not None:
            link_data = {
                'source': r.start_node.element_id,
                'target': r.end_node.element_id,
                'type': r.type,
            }
            if r.type == 'MATCHES':
                link_data['score'] = r.get('score', None)
                link_data['method'] = r.get('method', None)
            links.append(link_data)
    return {'nodes': list(nodes_map.values()), 'links': links}


@graph_bp.route('/graph/full')
def get_full_graph():
    """Get the complete entity resolution graph.
    ---
    tags:
      - Graph
    parameters:
      - name: limit
        in: query
        type: integer
        default: 500
    responses:
      200:
        description: Full graph data
    """
    driver = get_driver()
    limit = request.args.get('limit', 500, type=int)
    with driver.session() as session:
        data = run_and_collect(session, """
            MATCH (n)
            OPTIONAL MATCH (n)-[r]->(m)
            RETURN n, r, m
            LIMIT $limit
        """, limit=limit)
    return jsonify(data)


@graph_bp.route('/graph/entity/<entity_id>')
def get_entity_cluster(entity_id):
    """Get all records and attributes for a resolved entity.
    ---
    tags:
      - Graph
    parameters:
      - name: entity_id
        in: path
        type: string
        required: true
    responses:
      200:
        description: Entity cluster graph data
    """
    driver = get_driver()
    with driver.session() as session:
        data = run_and_collect(session, """
            MATCH (re:ResolvedEntity {entity_id: $entity_id})<-[:RESOLVED_TO]-(r:RawRecord)
            OPTIONAL MATCH (r)-[rel]->(attr)
            WHERE NOT attr:ResolvedEntity
            RETURN r AS n, rel AS r, attr AS m
            UNION
            MATCH (re:ResolvedEntity {entity_id: $entity_id})<-[res:RESOLVED_TO]-(r:RawRecord)
            RETURN r AS n, res AS r, re AS m
        """, entity_id=entity_id)
    return jsonify(data)


@graph_bp.route('/graph/search')
def search_records():
    """Search RawRecords by name, email, phone, SSN.
    ---
    tags:
      - Graph
    parameters:
      - name: q
        in: query
        type: string
        required: true
    responses:
      200:
        description: Search results as graph data
    """
    q = request.args.get('q', '')
    if not q:
        return jsonify({'nodes': [], 'links': []})
    driver = get_driver()
    with driver.session() as session:
        data = run_and_collect(session, """
            MATCH (r:RawRecord)
            WHERE toLower(r.first_name) CONTAINS $q
               OR toLower(r.last_name) CONTAINS $q
               OR r.phone CONTAINS $q
               OR toLower(r.email) CONTAINS $q
               OR r.ssn CONTAINS $q
               OR r.source_id CONTAINS $q
            OPTIONAL MATCH (r)-[rel]->(m)
            RETURN r AS n, rel AS r, m
        """, q=q.lower())
    return jsonify(data)


@graph_bp.route('/graph/entities')
def list_entities():
    """List all resolved entities with member details.
    ---
    tags:
      - Graph
    responses:
      200:
        description: List of resolved entities
    """
    driver = get_driver()
    with driver.session() as session:
        result = session.run("""
            MATCH (re:ResolvedEntity)<-[:RESOLVED_TO]-(r:RawRecord)
            WITH re, collect({
                source_id: r.source_id,
                first_name: r.first_name,
                last_name: r.last_name,
                source_system: r.source_system
            }) AS members
            RETURN re.entity_id AS entity_id, re.member_count AS member_count, members
            ORDER BY re.member_count DESC
        """)
        entities = []
        for rec in result:
            entities.append({
                'entity_id': rec['entity_id'],
                'member_count': rec['member_count'],
                'members': rec['members'],
            })
    return jsonify({'entities': entities})


@graph_bp.route('/graph/schema')
def get_schema():
    """Return available node labels and relationship types.
    ---
    tags:
      - Graph
    responses:
      200:
        description: Schema information
    """
    driver = get_driver()
    with driver.session() as session:
        labels_result = session.run("MATCH (n) RETURN DISTINCT labels(n) AS label")
        labels = []
        for record in labels_result:
            for lbl in record['label']:
                if lbl not in labels:
                    labels.append(lbl)
        rel_result = session.run("MATCH ()-[r]->() RETURN DISTINCT type(r) AS relationshipType")
        rel_types = [record['relationshipType'] for record in rel_result]
    return jsonify({
        'nodeLabels': labels,
        'relationshipTypes': rel_types,
        'nodeColors': NODE_COLORS,
    })
