# Neo4j Entity Resolution

A graph-based entity resolution system that identifies and links duplicate records across multiple data sources using Neo4j, Flask, and React.

![Entity Resolution GUI](Entity%20Resolution%20GUI.png)
*Full application view: sidebar controls on the left, interactive force-directed graph on the right showing record clusters connected by shared attributes.*

![Left Panel](Left%20Pnael.png)
*Sidebar panel: data upload with column mapping, resolution controls with threshold slider, statistics summary, and resolved entity list with clickable clusters.*

## Overview

Entity resolution is the process of determining whether multiple records from different sources refer to the same real-world entity. This application uses a Neo4j graph database to model records and their shared attributes, then applies a three-phase matching algorithm to identify duplicates.

## Architecture

| Service | Technology | Port |
|---------|-----------|------|
| Database | Neo4j 5 + Graph Data Science | 7476 (browser), 7689 (bolt) |
| Backend | Flask / Python | 5001 |
| Frontend | React 19 + Vite | 3006 |

All three services are orchestrated with Docker Compose and communicate over a shared network.

## How It Works

### Data Ingestion

Users upload CSV, JSON, or Excel (.xlsx) files through the web interface (or load the built-in sample dataset). The upload flow uses a two-step column mapping process:

1. **Preview** -- The uploaded file is parsed and the detected columns are displayed alongside the expected target fields (source_id, first_name, last_name, dob, ssn, phone, email, address, etc.).
2. **Map** -- Each target field has a dropdown to select which source column maps to it. Columns matching by name are auto-selected. A live preview table shows the first 5 rows with the current mapping applied.
3. **Ingest** -- Submit the mapping to ingest records into Neo4j.

This means input files can use any column names -- they don't need to match the internal field names exactly.

Each record becomes a `RawRecord` node in Neo4j. Shared attributes (phone, email, SSN, date of birth, address) are created as separate nodes using `MERGE`, so records sharing the same attribute are naturally connected through the graph.

### Three-Phase Resolution Algorithm

**Phase 1 -- Exact Attribute Matching**
Finds record pairs that share any attribute node (same phone number, email, SSN, etc.) and creates `MATCHES` edges with a score of 1.0.

**Phase 2 -- Fuzzy Name Matching**
For record pairs that share at least one attribute but weren't matched in Phase 1, compares full names using Jaro-Winkler string similarity. If the similarity score meets the configurable threshold (default 0.85), a `MATCHES` edge is created.

**Phase 3 -- Connected Components**
Runs BFS over all `MATCHES` edges to find clusters of related records. Each cluster becomes a `ResolvedEntity` node, and all member records are linked to it via `RESOLVED_TO` edges.

### Graph Data Model

```
RawRecord --HAS_PHONE--> Phone
RawRecord --HAS_EMAIL--> Email
RawRecord --HAS_SSN----> SSN
RawRecord --HAS_DOB----> DOB
RawRecord --HAS_ADDRESS-> Address
RawRecord --MATCHES-----> RawRecord      (score, method)
RawRecord --RESOLVED_TO-> ResolvedEntity
```

## Getting Started

### Prerequisites

- Docker and Docker Compose

### Run the Application

```bash
docker compose up --build
```

Once all services are healthy, open **http://localhost:3006** in your browser.

### Usage

1. **Upload data** -- Use the sidebar to upload a CSV, JSON, or Excel file. A column mapping UI lets you match your file's columns to the expected fields. Alternatively, click "Load Sample Data" to use the built-in example dataset (10 records from 6 sources).
2. **Run resolution** -- Adjust the name match threshold if needed, then click "Run Entity Resolution."
3. **Explore results** -- The interactive force-directed graph visualizes records, shared attributes, match edges, and resolved entities.
4. **Export** -- Click "Export Results as Excel" to download an .xlsx file with two sheets: "All Records" (every record with its entity assignment) and "Resolved Entities" (one golden record per entity).

### Graph Interactions

- **Click a node or edge** to view its properties in the detail panel.
- **Click a resolved entity in the sidebar** to zoom the graph canvas into that entity's cluster, showing only its member records and their shared attributes.
- **Drag a node** to pin it in place; right-click to unpin or remove it.
- **Resize the sidebar** by dragging its right edge (min 280px, max 600px).
- **Search** by name, phone, SSN, email, or source ID to filter the graph to matching records.
- **Toggle dark/light theme** with the sun/moon button above the graph.

### Sample Data

The included sample dataset contains 10 records across 6 source systems (DMV, IRS, Hospital, Bank, School, Insurance, Utility) with intentional duplicates:

- Name variations (John Smith / Jon Smth)
- Nickname differences (Robert Johnson / Bob Johnson)
- Partial attribute overlap (some records missing phone, email, or address)
- Address format differences (123 Main St Apt 4 / 123 Main Street #4)

### Neo4j Browser

Access the Neo4j browser directly at **http://localhost:7476** (credentials: neo4j / password) to run Cypher queries against the graph.

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| POST | /api/ingest/upload | Upload CSV/JSON file (direct ingest) |
| POST | /api/ingest/preview | Parse file and return columns for mapping |
| POST | /api/ingest/mapped | Apply column mapping and ingest records |
| POST | /api/ingest/sample | Load built-in sample data |
| POST | /api/ingest/clear | Clear all data |
| POST | /api/resolve/run | Run entity resolution |
| GET | /api/resolve/stats | Get resolution statistics |
| GET | /api/resolve/export | Export results as Excel (.xlsx) |
| GET | /api/graph/full | Get complete graph |
| GET | /api/graph/entity/:id | Get single entity cluster |
| GET | /api/graph/search?q= | Search records |
| GET | /api/graph/entities | List all resolved entities |
| GET | /api/graph/schema | Get graph schema info |

## Project Structure

```
neo4tune_entity_resolution/
  docker-compose.yml
  server/
    app.py                  # Flask entry point
    db_client.py            # Neo4j driver singleton
    graph_builder.py        # Data ingestion, parsing (CSV/JSON/XLSX), graph construction
    resolver.py             # Three-phase resolution algorithm
    routes/
      ingest.py             # Upload and data management endpoints
      resolve.py            # Resolution and export endpoints
      graph.py              # Graph query endpoints
    sample_data/
      sample_records.csv      # Built-in example dataset
      sample_alt_columns.csv  # Test file with alternate column names
  client/
    src/
      App.jsx               # Main application component
      api.js                # Axios API client
      constants.js          # Node/edge colors and display config
      hooks/
        useGraphData.js     # Graph state management
      components/
        GraphCanvas.jsx     # Force-directed graph visualization
        UploadPanel.jsx     # File upload with column mapping UI
        ResolutionPanel.jsx # Resolution controls and export
        StatsPanel.jsx      # Resolution statistics display
        NodeDetail.jsx      # Node property inspector
```
