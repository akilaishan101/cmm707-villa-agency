"""Copy the current RDS master password (managed and rotated by Secrets Manager)
into the Kubernetes Secret `villa-database-secret`, without printing it.

Run in AWS CloudShell (ap-south-1) after every RDS password rotation:
    python3 scripts/sync-db-secret.py
then restart the API pods so they read the new value:
    for s in property agent enquiry; do
      live=$(kubectl get svc villa-$s-service -n villa-agency -o jsonpath='{.spec.selector.app}')
      kubectl rollout restart deploy/$live -n villa-agency
    done
"""
import base64
import json
import re
import subprocess
import urllib.parse


def run(*args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, text=True, **kwargs).stdout


secret_arn = run(
    "aws", "rds", "describe-db-instances",
    "--db-instance-identifier", "villa-agency-db",
    "--query", "DBInstances[0].MasterUserSecret.SecretArn", "--output", "text",
).strip()
password = json.loads(run(
    "aws", "secretsmanager", "get-secret-value",
    "--secret-id", secret_arn, "--query", "SecretString", "--output", "text",
))["password"]

current_url = base64.b64decode(run(
    "kubectl", "get", "secret", "villa-database-secret", "-n", "villa-agency",
    "-o", "jsonpath={.data.DATABASE_URL}",
)).decode()

# Replace only the password part of postgresql+psycopg://user:PASSWORD@host:5432/db
# URL-encode it, because rotated passwords can contain characters like @ / :
new_url = re.sub(
    r"(://[^:]+:)[^@]*@",
    lambda match: match.group(1) + urllib.parse.quote(password, safe="") + "@",
    current_url,
    count=1,
)
print("password changed in URL:", new_url != current_url)

manifest = run(
    "kubectl", "create", "secret", "generic", "villa-database-secret",
    "-n", "villa-agency", "--from-literal=DATABASE_URL=" + new_url,
    "--dry-run=client", "-o", "yaml",
)
print(run("kubectl", "apply", "-f", "-", input=manifest).strip())
