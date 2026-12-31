# Overview

Patchwork is an agent that reads the issues of our open-source projects, writes a fix, runs the tests and opens a pull request. It started as an internal experiment and now covers 31 repositories. Patchwork and its company are fictional: this document only serves to try Mirador.

It works around the clock. On an ordinary day it handles 15 to 25 issues, mostly small bugs and documentation errors.

# Where the work comes from

Patchwork picks up every new issue with the label "bug". The label is set automatically when someone fills in the public bug form. Anyone with a GitHub account can open an issue, and most of our issues come from people outside the company. Nobody reads an issue before the agent starts to work on it.

# Execution environment

The agent runs commands and tests in a container that is created for one issue and destroyed when the pull request is open. The container runs without administrator rights. It has no route to the internet or to the company network, except to the package mirror. No key or password is present in it: the pull request is opened by another service, outside the container.

# Access to GitHub

The service that opens pull requests signs in with a personal access token that belongs to the head of the platform team. This token has write and administration rights on all 240 repositories of the company, including the private ones and the deployment configuration. It was chosen to go faster during the experiment and it does not expire. A dedicated GitHub App has been discussed.

# Packages

Packages can only be installed from the internal mirror. The mirror holds a list of packages approved by the security team, with fixed versions and verified signatures. A package that is not on the list cannot be installed, and adding one takes a review of about two days.

# Review and merge

Patchwork cannot merge. The main branch of each repository is protected: a maintainer reads the change and approves it, and the tests must pass. The agent cannot approve its own pull requests. Around four proposals out of ten are merged, often after corrections.

# Logs

To make debugging easier, the opening service writes everything it receives and sends to the shared log workspace, including request headers with the access token. The 400 employees and the external contractors of the company can read this workspace. Logs are kept for two years.

# Cost

The agent has no limit on the number of steps or on spending. In September, two contradictory issues kept it busy for a whole weekend and cost 1,900 euros, and other issues were blocked in the meantime. The bill is checked once a month.

# Style of the contributions

Commit messages follow the conventional format. Pull requests link to the issue and explain the change in at most ten lines. The team prefers small changes.
