"""
One-time setup script: stores the Lakebase connection URL in a Databricks
secret scope so the app can read it at runtime.

Run it locally (with the Databricks CLI configured) or from a notebook.
Never commit the secret value anywhere.

Usage:
    python setup_secrets.py                      # uses the defaults below
    python setup_secrets.py --scope my_scope --key my-key

The scope and key must match LAKEBASE_SECRET_SCOPE / LAKEBASE_SECRET_KEY in
app.yaml. Use a different scope and key for each app, otherwise you will
overwrite another app's secret.
"""
import argparse
import getpass
import sys

from databricks.sdk import WorkspaceClient
from databricks.sdk.service import workspace

DEFAULT_SCOPE = "database_task1"
DEFAULT_KEY = "lakebase-url_task_1"


def main() -> int:
    parser = argparse.ArgumentParser(description="Store the Lakebase URL as a Databricks secret.")
    parser.add_argument("--scope", default=DEFAULT_SCOPE, help="secret scope name")
    parser.add_argument("--key", default=DEFAULT_KEY, help="secret key name")
    parser.add_argument(
        "--principal",
        help="optional user or service principal to grant READ on the scope. "
        "Omit it if the app already reads the secret via its Resources config.",
    )
    args = parser.parse_args()

    w = WorkspaceClient()

    existing_scopes = {s.name for s in w.secrets.list_scopes()}
    if args.scope not in existing_scopes:
        w.secrets.create_scope(scope=args.scope)
        print(f"Created scope '{args.scope}'.")
    else:
        existing_keys = {s.key for s in w.secrets.list_secrets(scope=args.scope)}
        if args.key in existing_keys:
            answer = input(
                f"'{args.key}' already exists in scope '{args.scope}'. "
                "Overwriting it will affect any app that uses it. Overwrite? [y/N] "
            )
            if answer.strip().lower() != "y":
                print("Aborted - nothing changed.")
                return 1

    w.secrets.put_secret(
        scope=args.scope,
        key=args.key,
        string_value=getpass.getpass("Paste your Lakebase URL: "),
    )
    print(f"Stored secret '{args.key}' in scope '{args.scope}'.")

    if args.principal:
        w.secrets.put_acl(
            scope=args.scope,
            principal=args.principal,
            permission=workspace.AclPermission.READ,
        )
        print(f"Granted READ on '{args.scope}' to '{args.principal}'.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
