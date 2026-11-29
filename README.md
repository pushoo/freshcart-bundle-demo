# FreshCart bundle demo

Demo project for Episodes 25 to 28 of the Databricks Data Engineer Associate playlist: Git folders, Declarative Automation Bundles (formerly Databricks Asset Bundles), and CI/CD with GitHub Actions.

| File | What it is |
|---|---|
| `databricks.yml` | The bundle: name, variables, and the `dev` and `prod` targets |
| `resources/freshcart_job.yml` | The `freshcart_daily` job: land a batch, then build a gold table |
| `src/` | The two notebooks and the FreshCart data generator they use |
| `ci/validate.yml` | Validates the bundle on every pull request. Copied into `.github/workflows/` in Ep 28 |
| `ci/deploy.yml` | Deploys to `prod` when a change is merged into `main`. Copied into `.github/workflows/` in Ep 28 |

## Try it

```bash
databricks bundle validate            # dev is the default target
databricks bundle deploy              # creates "[dev <you>] freshcart_daily_dev"
databricks bundle run freshcart_daily
databricks bundle deploy --target prod
```

`dev` writes to `freshcart.dev.daily_orders`, `prod` to `freshcart.prod.daily_orders`. Same code, different variable values.

## Secrets stay out of the repo

The workflows in `ci/` stay switched off until Ep 28, when they move into `.github/workflows/` and the Databricks sign-in is set up. They sign in with workload identity federation: GitHub gives the runner a short-lived token for a Databricks service principal, so no password or access token is stored anywhere in this repository. The workspace address is read from the `DATABRICKS_HOST` repository secret.

Independent study project. Not affiliated with or endorsed by Databricks.
