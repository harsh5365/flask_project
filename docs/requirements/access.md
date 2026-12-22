# Accounts and visibility

[Requirements](../../requirements.md) · [Open decisions](open-decisions.md)

- **ACC-01** Require a signed-in account for all application features, including public discovery. Use Keycloak as the sole identity and authorization provider for the application and Grafana. Offer login and self-registration through Keycloak. Give new accounts the user role without admin privileges. Authenticate with OpenID Connect over OAuth 2.0 and use Keycloak access tokens for API authorization. Enforce Keycloak permissions and current resource ownership and visibility in the API.
- **ACC-02** Each prompt has an owner. New prompts default to private. Only the owner can access a private prompt. All signed-in users can discover and run public prompts. Other users modify their own forks.
- **ACC-03** Making a prompt private immediately restricts the original and its entire history. Apply the current permission to search, Explore, collections, bookmarks, direct links and execution. An independent fork retains its own visibility.
- **ACC-04** Reserve [analytics](analytics.md), featured prompt curation, credit grants and platform-funded model controls for admins.

## Acceptance check

Pause indexing after a public prompt has been bookmarked and forked. Make the original private. A second user cannot retrieve its title, summary or versions through stale results or run a known version ID. The fork is still accessible to its owner.
