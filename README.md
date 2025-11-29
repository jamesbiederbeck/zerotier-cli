# ZeroTier CLI Tool

A comprehensive command-line interface for managing ZeroTier networks and members.

## Installation

1. Clone the repository and navigate to the project directory
2. Create and activate a virtual environment:
   ```bash
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   uv add requests python-dotenv
   ```
4. Install the CLI tool:
   ```bash
   uv pip install -e .
   ```

## Configuration

Set your ZeroTier API token in a `.env` file:

```bash
ZT_API_KEY=your_api_token_here
```

You can generate an API token by logging into [ZeroTier Central](https://my.zerotier.com) and creating one on the Account page.

## Usage

### Bash Completion

To enable bash completion for faster command entry:

```bash
# Generate and install completion script
ztcli completion bash > ~/.local/share/bash-completion/completions/ztcli

# Or for current session only
source <(ztcli completion bash)
```

For zsh:
```bash
ztcli completion zsh > ~/.zsh/completion/_ztcli
```

### Cache Management

The CLI caches network and member data locally (in `~/.cache/ztcli/cache.db`) to speed up completions and reduce API calls. Cache entries expire after 5 minutes.

**Show cache statistics:**
```bash
ztcli cache-info
```

**Refresh cache from API:**
```bash
ztcli refresh-cache
```

**Clear all cached data:**
```bash
ztcli clear-cache
```

**Bypass cache for a single command:**
```bash
ztcli --no-cache networks
ztcli --no-cache members <network_id>
```

#### Cache Database Schema

The cache uses SQLite with the following structure:

**Networks table:**
- `network_id` (PRIMARY KEY) - Network ID
- `name` - Network name
- `description` - Network description
- `private` - Whether network is private (0/1)
- `member_count` - Total member count
- `updated_at` - Last cache update timestamp

**Members table:**
- `network_id, node_id` (PRIMARY KEY) - Composite key
- `member_id` - Full member ID
- `name` - Member name
- `description` - Member description
- `authorized` - Authorization status (0/1)
- `ip_assignments` - JSON array of assigned IPs
- `updated_at` - Last cache update timestamp

Indexes are created on `network_id` and `updated_at` columns for fast lookups.

### Account Status

Get your account status and information:

```bash
ztcli status
```

### Network Management

**List all networks:**
```bash
ztcli networks
```

**Get specific network details:**
```bash
ztcli network <network_id>
```

**Create a new network:**
```bash
ztcli create-network
ztcli create-network --name "My Network"
```

### Member Management

**List all members in a network:**
```bash
ztcli members <network_id>
```

**Get specific member details:**
```bash
ztcli member <network_id> <member_id>
```

**Authorize a member:**
```bash
ztcli authorize <network_id> <member_id>
```

**Deauthorize a member:**
```bash
ztcli deauthorize <network_id> <member_id>
```

### Help

Get help on available commands:
```bash
ztcli --help
ztcli <command> --help
```

## API Client Library

The project also includes a comprehensive Python client library (`ztcli.zerotier_client`) that can be used programmatically:

```python
from ztcli.zerotier_client import ZeroTierClient

# Initialize client (reads ZT_API_KEY from environment)
client = ZeroTierClient()

# Or provide API key directly
client = ZeroTierClient(api_key='your_token')

# List networks
networks = client.list_networks()

# Get network details
network = client.get_network('network_id')

# Create a network
new_network = client.create_network({'config': {'name': 'My Network'}})

# List members
members = client.list_network_members('network_id')

# Authorize a member
client.authorize_member('network_id', 'member_id')

# And much more...
```

### Available API Methods

The `ZeroTierClient` class provides methods for all ZeroTier Central API endpoints:

#### Utility
- `get_status()` - Get account status
- `get_random_token()` - Generate a random token

#### Networks
- `list_networks()` - List all networks
- `create_network(config)` - Create a new network
- `get_network(network_id)` - Get network details
- `update_network(network_id, config)` - Update network
- `delete_network(network_id)` - Delete network

#### Network Members
- `list_network_members(network_id)` - List members
- `get_network_member(network_id, member_id)` - Get member details
- `update_network_member(network_id, member_id, config)` - Update member
- `authorize_member(network_id, member_id)` - Authorize member
- `deauthorize_member(network_id, member_id)` - Deauthorize member
- `delete_network_member(network_id, member_id)` - Delete member

#### Users
- `get_user(user_id)` - Get user details
- `update_user(user_id, config)` - Update user
- `delete_user(user_id)` - Delete user
- `add_api_token(user_id, token_name, token)` - Add API token
- `delete_api_token(user_id, token_name)` - Delete API token

#### Organizations (Paid accounts only)
- `get_organization()` - Get your organization
- `get_organization_by_id(org_id)` - Get organization by ID
- `get_organization_members(org_id)` - List organization members
- `list_organization_invitations()` - List invitations
- `invite_user_to_organization(email)` - Invite user
- `get_organization_invitation(invite_id)` - Get invitation
- `accept_organization_invitation(invite_id)` - Accept invitation
- `decline_organization_invitation(invite_id)` - Decline invitation

## Rate Limits

- **Paid users:** 100 requests/second
- **Free users:** 20 requests/second

## License

Apache 2.0
