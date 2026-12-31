# GitHub sign-in in front of the interface. GitHub only proves who someone is:
# the interface itself refuses every account missing from allowed_github_ids.
locals {
  web_name = "ca-${local.name}-web"
  web_url  = "https://${local.web_name}.${azurerm_container_app_environment.main.default_domain}"

  # Both secrets are stored by hand, so they never enter Terraform or its state.
  signin_secret_name = "github-signin-secret"
  openai_key_url     = "${azurerm_key_vault.main.vault_uri}secrets/openai-api-key"
}

resource "azurerm_key_vault" "main" {
  name                       = "kv-${local.name}-${local.suffix}"
  resource_group_name        = azurerm_resource_group.main.name
  location                   = azurerm_resource_group.main.location
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  soft_delete_retention_days = 7
  # The environment is destroyed between sessions, so its name must be reusable.
  purge_protection_enabled = false
  tags                     = local.tags
}

# Limited to this secret: the interface cannot read the OpenAI key.
resource "azurerm_role_assignment" "web_secret" {
  scope                = "${azurerm_key_vault.main.id}/secrets/${local.signin_secret_name}"
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.main["web"].principal_id
  principal_type       = "ServicePrincipal"
}

# Lets whoever applies this configuration store the secrets by hand.
resource "azurerm_role_assignment" "vault_owner" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.current.object_id
}

# Limited to this secret: the backend cannot read the sign-in one.
resource "azurerm_role_assignment" "openai_key" {
  for_each = var.openai_direct ? toset(["app", "setup"]) : toset([])

  scope                = "${azurerm_key_vault.main.id}/secrets/openai-api-key"
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.main[each.key].principal_id
  principal_type       = "ServicePrincipal"
}

resource "azapi_resource" "web_auth" {
  count = local.running

  type      = "Microsoft.App/containerApps/authConfigs@2025-07-01"
  name      = "current"
  parent_id = azurerm_container_app.web[0].id

  body = {
    properties = {
      platform = { enabled = true }
      globalValidation = {
        unauthenticatedClientAction = "RedirectToLoginPage"
        redirectToProvider          = "github"
      }
      identityProviders = {
        gitHub = {
          enabled = true
          registration = {
            clientId                = var.github_client_id
            clientSecretSettingName = "signin-secret"
          }
        }
      }
    }
  }
}
