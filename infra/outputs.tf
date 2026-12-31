output "web_url" {
  description = "Public address of the interface."
  value       = local.web_url
}

output "github_callback_url" {
  description = "Callback address to give to the GitHub OAuth app."
  value       = "${local.web_url}/.auth/login/github/callback"
}

output "key_vault_name" {
  description = "Vault that receives the secrets stored by hand."
  value       = azurerm_key_vault.main.name
}

output "github_secrets" {
  description = "Identifiers for the GitHub production environment. Not passwords, but stored as secrets to stay out of public logs."
  value = {
    AZURE_CLIENT_ID       = azurerm_user_assigned_identity.main["deploy"].client_id
    AZURE_TENANT_ID       = data.azurerm_client_config.current.tenant_id
    AZURE_SUBSCRIPTION_ID = var.subscription_id
  }
}

output "github_variables" {
  description = "Repository variables to set on GitHub."
  value = {
    AZURE_RESOURCE_GROUP = azurerm_resource_group.main.name
    AZURE_NAME           = local.name
  }
}
