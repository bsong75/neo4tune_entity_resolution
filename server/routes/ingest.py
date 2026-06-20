import os
from flask import Blueprint, request, jsonify
from db_client import get_driver
from graph_builder import (
    ingest_records, parse_csv, parse_json, parse_xlsx,
    extract_preview, clear_all, TARGET_FIELDS,
)

ingest_bp = Blueprint('ingest', __name__)


@ingest_bp.route('/ingest/upload', methods=['POST'])
def upload_records():
    """Upload CSV or JSON file for ingestion.
    ---
    tags:
      - Ingest
    consumes:
      - multipart/form-data
    parameters:
      - name: file
        in: formData
        type: file
        required: true
        description: CSV or JSON file with records
    responses:
      200:
        description: Ingestion results
      400:
        description: No file or unsupported format
    """
    file = request.files.get('file')
    if not file:
        return jsonify({'error': 'No file provided'}), 400

    content = file.read().decode('utf-8')
    filename = file.filename.lower()

    if filename.endswith('.csv'):
        records = parse_csv(content)
    elif filename.endswith('.json'):
        records = parse_json(content)
    else:
        return jsonify({'error': 'Unsupported file type. Use .csv or .json'}), 400

    if not records:
        return jsonify({'error': 'No records found in file'}), 400

    driver = get_driver()
    result = ingest_records(driver, records)
    return jsonify(result)


@ingest_bp.route('/ingest/preview', methods=['POST'])
def preview_file():
    """Parse uploaded file and return column names + preview rows.
    ---
    tags:
      - Ingest
    consumes:
      - multipart/form-data
    parameters:
      - name: file
        in: formData
        type: file
        required: true
        description: CSV, JSON, or Excel file with records
    responses:
      200:
        description: Column names, preview rows, and all parsed records
      400:
        description: No file or unsupported format
    """
    file = request.files.get('file')
    if not file:
        return jsonify({'error': 'No file provided'}), 400

    filename = file.filename.lower()

    if filename.endswith('.csv'):
        content = file.read().decode('utf-8')
        records = parse_csv(content)
    elif filename.endswith('.json'):
        content = file.read().decode('utf-8')
        records = parse_json(content)
    elif filename.endswith('.xlsx'):
        records = parse_xlsx(file.read())
    else:
        return jsonify({'error': 'Unsupported file type. Use .csv, .json, or .xlsx'}), 400

    if not records:
        return jsonify({'error': 'No records found in file'}), 400

    columns, preview = extract_preview(records)
    return jsonify({
        'columns': columns,
        'preview': preview,
        'records': records,
        'total_rows': len(records),
        'target_fields': TARGET_FIELDS,
    })


@ingest_bp.route('/ingest/mapped', methods=['POST'])
def ingest_mapped():
    """Apply column mapping to records and ingest into Neo4j.
    ---
    tags:
      - Ingest
    parameters:
      - name: body
        in: body
        schema:
          type: object
          properties:
            records:
              type: array
              description: Parsed records from preview
            mapping:
              type: object
              description: Target field to source column mapping
    responses:
      200:
        description: Ingestion results
      400:
        description: Missing data or mapping
    """
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No JSON body provided'}), 400

    raw_records = data.get('records', [])
    mapping = data.get('mapping', {})

    if not raw_records:
        return jsonify({'error': 'No records provided'}), 400

    mapped_records = []
    for raw in raw_records:
        mapped = {}
        for target_field, source_col in mapping.items():
            if source_col and source_col in raw:
                mapped[target_field] = raw[source_col]
            else:
                mapped[target_field] = ''
        mapped_records.append(mapped)

    driver = get_driver()
    result = ingest_records(driver, mapped_records)
    return jsonify(result)


@ingest_bp.route('/ingest/sample', methods=['POST'])
def load_sample():
    """Load built-in sample records.
    ---
    tags:
      - Ingest
    responses:
      200:
        description: Sample data ingestion results
      404:
        description: Sample file not found
    """
    sample_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'sample_data', 'sample_records.csv')
    if not os.path.exists(sample_path):
        return jsonify({'error': 'Sample data file not found'}), 404

    with open(sample_path, 'r') as f:
        content = f.read()

    records = parse_csv(content)
    if not records:
        return jsonify({'error': 'No records found in sample file'}), 400

    driver = get_driver()
    result = ingest_records(driver, records)
    return jsonify(result)


@ingest_bp.route('/ingest/clear', methods=['POST'])
def clear_data():
    """Clear all data from the database.
    ---
    tags:
      - Ingest
    responses:
      200:
        description: Database cleared
    """
    driver = get_driver()
    clear_all(driver)
    return jsonify({'status': 'cleared'})
