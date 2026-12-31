# Plans the whole configuration against fake providers: no Azure account, no
# cost. Checks the promises that a careless edit could break silently.
mock_provider "azurerm" {
  mock_data "azurerm_client_config" {
    defaults = {
      tenant_id = "11111111-1111-1111-1111-111111111111"
      object_id = "22222222-2222-2222-2222-222222222222"
    }
  }
}
mock_provider "azapi" {}

variables {
  subscription_id = "00000000-0000-0000-0000-000000000000"
  budget_emails   = ["owner@example.com"]
  image_tag       = "abc123"

  running            = true
  github_client_id   = "Iv1.example"
  allowed_github_ids = ["1"]
}

run "nothing_billed_by_the_hour_until_asked" {
  command = plan

  variables {
    running = false
  }

  assert {
    condition = length(concat(
      azurerm_postgresql_flexible_server.main,
      azurerm_container_app.api,
      azurerm_container_app.web,
      azurerm_container_app_job.setup,
    )) == 0
    error_message = "The database and the containers must wait for running = true."
  }
}

run "refuses_to_run_open_to_everyone" {
  command = plan

  variables {
    allowed_github_ids = []
  }

  expect_failures = [azurerm_container_app.web]
}

run "locked_down_by_default" {
  command = plan

  assert {
    condition     = !azurerm_container_app.api[0].ingress[0].external_enabled
    error_message = "The API must stay private."
  }

  assert {
    condition     = !azurerm_cognitive_account.foundry.local_auth_enabled
    error_message = "The models must not accept API keys."
  }

  assert {
    condition     = !azurerm_postgresql_flexible_server.main[0].authentication[0].password_auth_enabled
    error_message = "The database must not accept passwords."
  }

  assert {
    condition = contains([
      for env in azurerm_container_app.web[0].template[0].container[0].env : env.value if env.name == "MIRADOR_ALLOWED_GITHUB_IDS"
    ], "1")
    error_message = "The interface must receive the list of allowed accounts."
  }

  assert {
    condition     = azurerm_container_app.web[0].template[0].container[0].readiness_probe[0].path == "/healthz/access"
    error_message = "A version that does not check accounts must never receive traffic."
  }

  assert {
    condition     = azapi_resource.web_auth[0].body.properties.globalValidation.unauthenticatedClientAction == "RedirectToLoginPage"
    error_message = "The interface must require sign-in."
  }

  assert {
    condition     = azapi_resource_action.standard_environment.body.properties.environmentMode == "WorkloadProfiles"
    error_message = "An express environment refuses Key Vault secrets and jobs."
  }

  assert {
    condition     = length(azurerm_consumption_budget_subscription.main.notification) == 3
    error_message = "The three budget alerts must exist."
  }
}

run "model_and_region_are_parameters" {
  command = plan

  variables {
    location   = "westus3"
    chat_model = { name = "gpt-5.1", version = "2025-11-13" }
  }

  assert {
    condition     = azurerm_resource_group.main.location == "westus3" && azurerm_cognitive_deployment.chat[0].model[0].name == "gpt-5.1"
    error_message = "The region and the model must follow the variables."
  }
}

run "only_the_database_moves_to_another_region" {
  command = plan

  variables {
    database_location = "spaincentral"
  }

  assert {
    condition     = azurerm_postgresql_flexible_server.main[0].location == "spaincentral" && azurerm_resource_group.main.location == "westus3"
    error_message = "Only the database must follow database_location."
  }

  assert {
    condition     = endswith(azurerm_postgresql_flexible_server.main[0].name, "-spaincentral")
    error_message = "A database in another region needs its own name."
  }
}

run "openai_direct_reads_its_key_from_the_vault" {
  command = plan

  variables {
    openai_direct = true
  }

  assert {
    condition     = length(azurerm_cognitive_deployment.chat) == 0 && length(azurerm_cognitive_deployment.embedding) == 0
    error_message = "The fallback must not depend on Azure models."
  }

  assert {
    condition = alltrue([
      for env in azurerm_container_app.api[0].template[0].container[0].env :
      env.secret_name == "openai-api-key" if env.name == "OPENAI_API_KEY"
      ]) && alltrue([
      for c in [azurerm_container_app.api[0].template[0].container[0], azurerm_container_app_job.setup[0].template[0].container[0]] :
      contains([for env in c.env : env.name], "OPENAI_API_KEY")
    ])
    error_message = "The OpenAI key must come from Key Vault."
  }

  assert {
    condition     = !contains([for env in azurerm_container_app.api[0].template[0].container[0].env : env.name], "OPENAI_BASE_URL")
    error_message = "The fallback must call OpenAI, not Azure."
  }
}
