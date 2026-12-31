# Azure infrastructure

Terraform configuration for running Mirador on Azure. The reasons behind each
choice are in [ADR-0012](../docs/adr/0012-azure-production.md).

```
browser ──► interface (public, GitHub sign-in)    ──► API (private) ──┬─► PostgreSQL + pgvector
                                                                     └─► chat and embedding models
```

Merging never creates or changes infrastructure. Applying is a manual step.

## First deployment

You need the Azure CLI, Terraform 1.11 or later, and the Owner role on the
subscription.

1. **Publish the images.** The first merge on `main` does it. Then make the two
   packages (`mirador-ai-api`, `mirador-ai-web`) public in their GitHub settings,
   so that Azure can pull them.
2. **Prepare the subscription**, once:
   ```bash
   az login
   ./bootstrap.sh <subscription-id> <region>
   ```
   Then run the `terraform init` command it prints.
3. **Check the region.** Student subscriptions allow only a few regions, listed in
   the portal under Policy > Assignments > Allowed resource deployment regions.
   In an allowed region, check the database sizes and the model quota:
   ```bash
   az postgres flexible-server list-skus --location westus3 --output table
   az cognitiveservices usage list --location westus3 --output table
   ```
   A listed size can still be refused at creation (`SkuNotAvailable`,
   `CapacityNotAvailable`). `database_location` then places the database alone in
   another allowed region.
4. **Describe the deployment**: `cp terraform.tfvars.example terraform.tfvars` and fill it in.
5. **Create the foundation.** With `running = false`, the default, nothing is billed
   by the hour: identities, vault, models, budget alerts and an empty container environment.
   ```bash
   terraform plan -out plan.tfplan
   terraform apply plan.tfplan
   ```
   A new role can take a few minutes to become effective. If a step is refused
   for that reason, plan and apply again.
6. **Set up the sign-in.** On GitHub, under Settings > Developer settings > OAuth
   Apps, create an application whose callback address is
   `terraform output -raw github_callback_url`. Put its client ID and the numeric IDs
   of the allowed accounts in `terraform.tfvars`, and its secret in the vault only:
   ```bash
   read -rs SIGNIN_SECRET
   az keyvault secret set --vault-name "$(terraform output -raw key_vault_name)" \
     --name github-signin-secret --value "$SIGNIN_SECRET" --output none
   unset SIGNIN_SECRET
   ```
7. **Connect GitHub Actions.** Create an environment named `production`, require your
   approval and restrict it to `main`. Add the values of
   `terraform output github_secrets` as secrets of that environment, and those of
   `terraform output github_variables` as repository variables.
8. **Start the application.** This is when hourly billing starts. Set `running = true`,
   plan and apply, then set the repository variable `AZURE_DEPLOY_ENABLED` to `true`.
9. **Run the Deploy workflow** with the same `image_tag`. It creates the database
   schema and loads the threat patterns; the application is not usable before.

## Day to day

- **Deploy**: merge on `main`, wait for CI, approve the deployment.
- **Roll back**: run the Deploy workflow by hand with an earlier commit SHA.
  Migrations are not reverted, so they must stay compatible with the previous version.
  Versions that do not check the allowed accounts never become ready, on purpose.
- **Pause for a few days**: `az postgres flexible-server stop`. Only its storage is
  billed while it is stopped, and Azure starts it again after seven days.
- **Stop paying**: set `AZURE_DEPLOY_ENABLED` to `false`, then `running = false`, plan
  and apply. This deletes the database and its reports, and keeps the foundation. To
  come back, repeat steps 8 and 9.
- **Destroy everything**: `terraform destroy`. The storage account holding the state
  remains, for a few cents a month.

## Fallback: call OpenAI directly

If the Azure model is unavailable or not good enough, store an OpenAI key in the
vault, then switch. The key never goes through Terraform:

```bash
read -rs OPENAI_KEY
az keyvault secret set --vault-name "$(terraform output -raw key_vault_name)" \
  --name openai-api-key --value "$OPENAI_KEY" --output none
unset OPENAI_KEY
```

Then set `openai_direct = true` in `terraform.tfvars`, plan and apply. OpenAI bills
these calls to its own account: the Azure credit and budget do not cover them.

## Cost

PostgreSQL is billed around the clock and is the main fixed cost: about $16 a month
for `B_Standard_B1ms` with 32 GB in West US 3 (public price, December 2026). Azure's free
offer for new customers, students included, covers 750 hours a month of this size and 32 GB
for 12 months: check in the portal, under Free services, that it applies to you.
Containers stop after 30 minutes without traffic, and models are billed per token
(`gpt-oss-120b`: $0.15 per million in, $0.60 out). The budget sends alerts at 50, 80 and
100 %, but does not stop anything.

## Checks

These need no Azure account and also run in CI:

```bash
terraform init -backend=false && terraform validate && terraform test
```
