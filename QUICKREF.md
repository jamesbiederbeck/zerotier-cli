# ZeroTier CLI Quick Reference

## Setup
```bash
# Install completion (bash)
ztcli completion bash > ~/.local/share/bash-completion/completions/ztcli

# Set API key in .env
echo "ZT_API_KEY=your_token_here" > .env

# Pre-populate cache
ztcli refresh-cache
```

## Common Commands

### Networks
```bash
ztcli networks                    # List all networks
ztcli network <network_id>        # Get network details
ztcli create-network --name "Lab" # Create new network
```

### Members
```bash
ztcli members <network_id>                       # List members
ztcli member <network_id> <member_id>            # Get member details
ztcli authorize <network_id> <member_id>         # Authorize member
ztcli deauthorize <network_id> <member_id>       # Deauthorize member
```

### Cache
```bash
ztcli cache-info       # Show cache statistics
ztcli refresh-cache    # Update cache from API
ztcli clear-cache      # Delete all cached data
ztcli --no-cache <cmd> # Bypass cache for one command
```

### Info
```bash
ztcli status           # Get account status
ztcli --help           # Show help
ztcli <cmd> --help     # Show command help
```

## Quick Examples

### List all your networks
```bash
ztcli networks
```

### Find members needing authorization
```bash
# Get members, then filter with jq
ztcli member <network_id> <member_id> | jq 'select(.config.authorized == false)'
```

### Check cache freshness
```bash
ztcli cache-info
```

### Force API refresh
```bash
ztcli --no-cache networks
```

## Cache Location
- Linux/Mac: `~/.cache/ztcli/cache.db`
- View schema: `sqlite3 ~/.cache/ztcli/cache.db .schema`
- Query cache: `sqlite3 ~/.cache/ztcli/cache.db "SELECT * FROM networks"`

## Tips

1. **First run**: Use `ztcli refresh-cache` to populate cache
2. **Completion**: Source completion script in your `.bashrc`
3. **Multiple accounts**: Use different `.env` files per directory
4. **Offline work**: Cache lasts 5 minutes, use `--no-cache` for fresh data
5. **Debugging**: Check `~/.cache/ztcli/cache.db` for cached data

## Keyboard Shortcuts (with completion)
```bash
ztcli <TAB>                    # Show all commands
ztcli net<TAB>                 # Complete to 'network' or 'networks'
ztcli networks <TAB>           # No completion (no args)
ztcli members <TAB>            # Would complete network IDs (if implemented)
```
