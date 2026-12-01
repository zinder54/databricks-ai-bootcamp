# Databricks AI Bootcamp: My Work

My hands-on projects and notes from the DataExpert.io three-day Databricks AI bootcamp, built on the Databricks platform.

The curriculum itself belongs to DataExpert.io and lives in their repo: [data-engineer-handbook / databricks-ai-bootcamp](https://github.com/DataExpert-io/data-engineer-handbook/tree/main/databricks-ai-bootcamp). This repo contains only my own code and notes.

## Progress

| Day | Topic | Status | What I built |
| --- | --- | --- | --- |
| [Day 1](./day-1-lakebase/) | Lakebase and a simple application | Done | A support-ticket tracker (Flask) backed by Lakebase Postgres, deployed on Databricks Apps |
| [Day 2](./day-2-vector-databases/) | Context engineering and vector databases | Not started | |
| [Day 3](./day-3-agent-bricks/) | Agent Bricks and end-to-end AI applications | Not started | |
| [Capstone](./capstone/) | | Not started | |

## Highlights

- **Day 1:** designed a two-table Postgres schema (tickets and messages with a foreign key), built create/edit/delete and priority handling into the app, and handled secrets through Databricks secret scopes rather than hardcoding them.

## Setup notes

- A [Databricks Free Edition](https://signup.databricks.com/) workspace is enough to follow along.
- Secrets (database URLs, API keys) are stored in Databricks secret scopes and never committed. Each project's README explains the setup.

## Repo layout

```
.
├── day-1-lakebase/            # Flask + Lakebase ticket tracker
│   ├── app/                   # application code
│   ├── images/                # screenshots
│   ├── schema.sql             # database schema
│   └── README.md              # notes, setup and reflection
├── day-2-vector-databases/
├── day-3-agent-bricks/
└── capstone/
```

## Licence

My own code and notes are released under the [MIT licence](./LICENSE). Course materials remain the property of DataExpert.io.
