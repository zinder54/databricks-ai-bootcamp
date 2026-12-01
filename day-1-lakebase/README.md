# Day 1: Lakebase

A support-ticket tracker built with Flask and Lakebase (Databricks-managed Postgres), deployed as a Databricks App.

![Deployed app](./images/deployed_app.png)

Tickets can be created, filtered by status, updated (status and priority), deleted, and have message threads attached.

## What I built

- A Lakebase Postgres project with two tables: `tickets` (primary key `ticket_id`) and `ticket_messages` (foreign key `ticket_id` linking back to `tickets`). The schema is in [`schema.sql`](./schema.sql).
- A Flask app on top of that schema with endpoints to create, read, update and delete tickets and to add messages. I added a **priority** field (low, medium, high, urgent) to both the tables and the app.
- Deployment on Databricks Apps, using a Databricks Git folder as the app source.
- Secrets handled through a Databricks secret scope that the app reads at runtime. The app resource is set to read it.

| Tickets table | Messages table |
| --- | --- |
| ![tickets](./images/table_tickets.png) | ![messages](./images/table_ticket_messages.png) |

The live app runs inside my Databricks workspace, so its URL isn't published here.

## How it works

```
Browser -> Flask app (Databricks Apps) -> Lakebase Postgres
                      |
                      +-- reads the connection URL from a Databricks secret scope
```

| File | Purpose |
| --- | --- |
| `app/app.py` | Flask routes and validation |
| `app/lakebase.py` | Postgres connection helper; fetches the URL from the secret scope |
| `app/setup_secrets.py` | One-time script to store the Lakebase URL as a secret |
| `app/app.yaml` | Databricks Apps run command and env vars (scope and key names) |
| `app/templates/index.html` | Single-page front end |
| `schema.sql` | Table definitions |

## Running it yourself

1. Create a Databricks workspace (Free Edition works) and a Lakebase Postgres project.
2. Run [`schema.sql`](./schema.sql) against the database.
3. Store the connection URL as a secret (it asks for it with a hidden prompt, so it never ends up in your shell history or in git):
   ```
   python app/setup_secrets.py --scope <your-scope> --key <your-key>
   ```
4. Set `LAKEBASE_SECRET_SCOPE` and `LAKEBASE_SECRET_KEY` in `app/app.yaml` to match, and give the app access to the secret under its **Resources** settings.
5. Create a Databricks App from a Git folder containing the `app/` directory. Python 3.10 or newer is required.

## What went wrong

While doing task 1 I accidentally overwrote the secret for my first Lakebase app. I reused the provided secret-setup script without changing the scope and key names, so the new app's secret replaced the old one. I also missed the permissions the app needed to read the secret. I had to delete and re-create the scope for the first app, then create a separate scope for the new one.

**Fix:** `setup_secrets.py` now takes `--scope` and `--key` arguments and asks for confirmation before overwriting an existing secret.

## What I learned

- Databricks setup is straightforward once you know where to go.
- Linking a Git folder, the workspace and an app together is powerful: the data and the code stay connected.
- Change Data Feed (CDF) can propagate additions, updates and deletions to another database without hurting database latency. It's only available on the paid tier.
- Genie can use workspace data to fetch from and update a Lakebase app, improve its CSS and usability, and add features such as delete. It works best when you start from a plain `app.py` like this one.
- Genie can also suggest improvements, write the code into your files, and schedule tasks.

## Reflection

- **Hardest part:** the secrets setup, mostly my own fault (see above). Working out the right roles and permissions was also a challenge.
- **Easier than expected:** connecting to the database and reading and writing from the app was straightforward.
- **Next improvement:** make the status counts at the top of the app clickable, so selecting one filters the list to tickets with that status.

## Known limitations

- Ticket and message IDs are generated with `MAX(id) + 1`, which can collide if two people create records at the same moment. An identity column would fix this.
- Each query opens its own connection, so multi-step operations (such as creating a ticket and its first message) aren't a single transaction.
- `title` is limited to 32 characters by the current schema.
