# aiida-mpstructures

> **Experimental.** This repository is a work in progress and is not intended for production use.

An [AiiDA](https://www.aiida.net/) plugin for interfacing with the [Materials Project API](https://materialsproject.org/) to fetch crystal structures with full provenance tracking.

## What it does

Given a chemical formula (e.g. `InAs`), the plugin:

1. Queries the Materials Project for all matching materials
2. Selects the entry with the **lowest energy above hull**
3. Returns the crystal structure as an AiiDA `StructureData` node
4. Stores the full candidate list, ranking, and selection metadata in the provenance graph

## Installation

```bash
pip install -e ".[dev]"
```

Requires a Materials Project API key — get one at [materialsproject.org](https://next.materialsproject.org/api).

```bash
export MP_API_KEY=your_key_here
```
