import argparse
import json
import sys
from tabulate import tabulate
from ztcli.zerotier_client import ZeroTierClient, ZeroTierAPIError
from ztcli.cache import ZeroTierCache


def format_json(data):
    """Pretty print JSON data"""
    return json.dumps(data, indent=2)


def list_networks(client, use_cache=True):
    """List all ZeroTier networks"""
    try:
        cache = ZeroTierCache()
        networks = None
        
        # Try cache first if enabled
        if use_cache:
            networks = cache.get_networks()
            if networks:
                print("(Using cached data)")
        
        # Fetch from API if cache miss or disabled
        if networks is None:
            networks = client.list_networks()
            # Update cache
            cache.cache_networks(networks)
        
        cache.close()
        
        if not networks:
            print("No networks found.")
            return
        
        print(f"\nFound {len(networks)} network(s):\n")
        
        # Prepare table data
        table_data = []
        for network in networks:
            if 'config' in network:
                # Full API response
                config = network.get('config', {})
                table_data.append([
                    network.get('id'),
                    config.get('name', 'Unnamed'),
                    network.get('description', 'No description'),
                    f"{network.get('totalMemberCount', 0)} total, {network.get('authorizedMemberCount', 0)} auth, {network.get('onlineMemberCount', 0)} online",
                    config.get('private', True)
                ])
            else:
                # Cached response
                table_data.append([
                    network.get('network_id'),
                    network.get('name', 'Unnamed'),
                    network.get('description', 'No description'),
                    f"{network.get('member_count', 0)} total",
                    network.get('private', True)
                ])
        
        headers = ['ID', 'Name', 'Description', 'Members', 'Private']
        print(tabulate(table_data, headers=headers, tablefmt='grid'))
    except ZeroTierAPIError as e:
        print(f"Error listing networks: {e}")


def list_members(client, network_id, use_cache=True):
    """List all members in a network"""
    try:
        cache = ZeroTierCache()
        members = None
        
        # Try cache first if enabled
        if use_cache:
            members = cache.get_members(network_id)
            if members:
                print("(Using cached data)")
        
        # Fetch from API if cache miss or disabled
        if members is None:
            members = client.list_network_members(network_id)
            # Update cache
            cache.cache_members(network_id, members)
        
        cache.close()
        
        if not members:
            print(f"No members found in network {network_id}.")
            return
        
        print(f"\nFound {len(members)} member(s) in network {network_id}:\n")
        
        # Prepare table data
        table_data = []
        for member in members:
            if 'config' in member:
                # Full API response
                config = member.get('config', {})
                table_data.append([
                    member.get('nodeId'),
                    member.get('name', 'Unnamed'),
                    member.get('description', 'No description'),
                    config.get('authorized', False),
                    ', '.join(config.get('ipAssignments', [])),
                    member.get('lastSeen', 'Never')
                ])
            else:
                # Cached response
                table_data.append([
                    member.get('node_id'),
                    member.get('name', 'Unnamed'),
                    member.get('description', 'No description'),
                    member.get('authorized', False),
                    ', '.join(member.get('ip_assignments', [])),
                    'N/A'
                ])
        
        headers = ['Node ID', 'Name', 'Description', 'Authorized', 'IP Assignments', 'Last Seen']
        print(tabulate(table_data, headers=headers, tablefmt='grid'))
    except ZeroTierAPIError as e:
        print(f"Error listing members: {e}")


def get_network(client, network_id):
    """Get details of a specific network"""
    try:
        network = client.get_network(network_id)
        print(format_json(network))
    except ZeroTierAPIError as e:
        print(f"Error getting network: {e}")


def get_member(client, network_id, member_id):
    """Get details of a specific member"""
    try:
        member = client.get_network_member(network_id, member_id)
        print(format_json(member))
    except ZeroTierAPIError as e:
        print(f"Error getting member: {e}")


def create_network(client, name=None):
    """Create a new network"""
    try:
        config = {}
        if name:
            config = {'config': {'name': name}}
        network = client.create_network(config)
        print(f"Created network: {network.get('id')}")
        print(format_json(network))
    except ZeroTierAPIError as e:
        print(f"Error creating network: {e}")


def authorize_member(client, network_id, member_id):
    """Authorize a member on a network"""
    try:
        member = client.authorize_member(network_id, member_id)
        print(f"Authorized member {member_id} on network {network_id}")
        print(format_json(member))
    except ZeroTierAPIError as e:
        print(f"Error authorizing member: {e}")


def deauthorize_member(client, network_id, member_id):
    """Deauthorize a member on a network"""
    try:
        member = client.deauthorize_member(network_id, member_id)
        print(f"Deauthorized member {member_id} on network {network_id}")
        print(format_json(member))
    except ZeroTierAPIError as e:
        print(f"Error deauthorizing member: {e}")


def get_status(client):
    """Get account status"""
    try:
        status = client.get_status()
        print(format_json(status))
    except ZeroTierAPIError as e:
        print(f"Error getting status: {e}")


def clear_cache():
    """Clear the cache"""
    try:
        cache = ZeroTierCache()
        cache.clear_all()
        cache.close()
        print("Cache cleared successfully")
    except Exception as e:
        print(f"Error clearing cache: {e}")


def show_cache_info():
    """Show cache statistics"""
    try:
        cache = ZeroTierCache()
        cursor = cache.conn.cursor()
        
        # Count networks
        cursor.execute('SELECT COUNT(*) FROM networks')
        network_count = cursor.fetchone()[0]
        
        # Count members
        cursor.execute('SELECT COUNT(*) FROM members')
        member_count = cursor.fetchone()[0]
        
        # Get cache location
        print(f"Cache location: {cache.db_path}")
        print(f"Networks cached: {network_count}")
        print(f"Members cached: {member_count}")
        
        if network_count > 0:
            print("\nCached networks:")
            cursor.execute('SELECT network_id, name, member_count, updated_at FROM networks ORDER BY name')
            rows = cursor.fetchall()
            table_data = [[row[0], row[1] or 'Unnamed', row[2], row[3]] for row in rows]
            headers = ['Network ID', 'Name', 'Members', 'Updated At']
            print(tabulate(table_data, headers=headers, tablefmt='grid'))
        
        cache.close()
    except Exception as e:
        print(f"Error showing cache info: {e}")


def refresh_cache(client):
    """Force refresh of cache from API"""
    try:
        cache = ZeroTierCache()
        
        # Fetch networks
        print("Fetching networks...")
        networks = client.list_networks()
        cache.cache_networks(networks)
        print(f"Cached {len(networks)} networks")
        
        # Fetch members for each network
        for network in networks:
            network_id = network.get('id')
            print(f"Fetching members for network {network_id}...")
            members = client.list_network_members(network_id)
            cache.cache_members(network_id, members)
            print(f"  Cached {len(members)} members")
        
        cache.close()
        print("\nCache refresh complete!")
    except ZeroTierAPIError as e:
        print(f"Error refreshing cache: {e}")


def generate_completion(shell='bash'):
    """Generate shell completion script"""
    try:
        import shtab
        
        # Create parser
        parser = argparse.ArgumentParser(
            prog='ztcli',
            description="ZeroTier CLI Tool - Manage your ZeroTier networks and members"
        )
        parser.add_argument("--version", action="version", version="ztcli 0.1.0")
        parser.add_argument("--no-cache", action="store_true", help="Bypass cache and fetch fresh data")
        
        subparsers = parser.add_subparsers(dest='command', help='Available commands')
        
        # Status command
        subparsers.add_parser('status', help='Get account status')
        
        # Cache commands
        subparsers.add_parser('clear-cache', help='Clear the local cache')
        subparsers.add_parser('refresh-cache', help='Refresh cache from API')
        subparsers.add_parser('cache-info', help='Show cache statistics')
        
        # Completion command
        comp_parser = subparsers.add_parser('completion', help='Generate shell completion script')
        comp_parser.add_argument('shell', nargs='?', default='bash', 
                                choices=['bash', 'zsh'], help='Shell type')
        
        # Network commands
        net_parser = subparsers.add_parser('networks', help='List all networks')
        
        net_get = subparsers.add_parser('network', help='Get network details')
        net_get.add_argument('network_id', help='Network ID')
        
        net_create = subparsers.add_parser('create-network', help='Create a new network')
        net_create.add_argument('--name', help='Network name', default=None)
        
        # Member commands
        mem_list = subparsers.add_parser('members', help='List all members in a network')
        mem_list.add_argument('network_id', help='Network ID')
        
        mem_get = subparsers.add_parser('member', help='Get member details')
        mem_get.add_argument('network_id', help='Network ID')
        mem_get.add_argument('member_id', help='Member/Node ID')
        
        mem_auth = subparsers.add_parser('authorize', help='Authorize a member')
        mem_auth.add_argument('network_id', help='Network ID')
        mem_auth.add_argument('member_id', help='Member/Node ID')
        
        mem_deauth = subparsers.add_parser('deauthorize', help='Deauthorize a member')
        mem_deauth.add_argument('network_id', help='Network ID')
        mem_deauth.add_argument('member_id', help='Member/Node ID')
        
        # Generate completion script
        completion_script = shtab.complete(parser, shell=shell)
        
        # Add custom completion functions for network IDs
        if shell == 'bash':
            # Inject network ID completion into the main completion function
            custom_code = '''
# Custom completion for network IDs from cache
_ztcli_complete_network_ids() {
    local cache_db="$HOME/.cache/ztcli/cache.db"
    if [ -f "$cache_db" ] && command -v sqlite3 >/dev/null 2>&1; then
        local networks=$(sqlite3 "$cache_db" "SELECT network_id FROM networks" 2>/dev/null)
        echo "$networks"
    fi
}

# Custom completion for member IDs from cache
_ztcli_complete_member_ids() {
    local network_id="$1"
    local cache_db="$HOME/.cache/ztcli/cache.db"
    if [ -f "$cache_db" ] && command -v sqlite3 >/dev/null 2>&1; then
        local members=$(sqlite3 "$cache_db" "SELECT node_id FROM members WHERE network_id='$network_id'" 2>/dev/null)
        echo "$members"
    fi
}
'''
            # Modify the main completion function to use cached network IDs
            modified_script = completion_script.replace(
                '  return 0\n}',
                '''  # Add custom network ID completion for network_id arguments (pos_0)
  if [[ "${current_action}" =~ _(network|members|member|authorize|deauthorize)_pos_0$ ]]; then
    local network_ids=$(_ztcli_complete_network_ids)
    if [ -n "$network_ids" ]; then
      COMPREPLY+=($(compgen -W "$network_ids" -- "${completing_word}"))
      return 0
    fi
  fi

  # Add custom member ID completion for member_id arguments (pos_1)
  if [[ "${current_action}" =~ _(member|authorize|deauthorize)_pos_1$ ]]; then
    # Extract network_id from COMP_WORDS (should be at index 2)
    local network_id="${COMP_WORDS[2]}"
    if [ -n "$network_id" ]; then
      local member_ids=$(_ztcli_complete_member_ids "$network_id")
      if [ -n "$member_ids" ]; then
        COMPREPLY+=($(compgen -W "$member_ids" -- "${completing_word}"))
        return 0
      fi
    fi
  fi

  return 0
}
'''
            )
            print(custom_code + modified_script)
        else:
            print(completion_script)
            
    except ImportError:
        print("Error: shtab not installed. Install with: uv add shtab")
        sys.exit(1)
    except Exception as e:
        print(f"Error generating completion: {e}")
        sys.exit(1)

def parse_args():
    parser = argparse.ArgumentParser(
        description="ZeroTier CLI Tool - Manage your ZeroTier networks and members"
    )
    parser.add_argument("--version", action="version", version="ztcli 0.1.0")
    parser.add_argument("--no-cache", action="store_true", help="Bypass cache and fetch fresh data")
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Status command
    subparsers.add_parser('status', help='Get account status')
    
    # Cache commands
    subparsers.add_parser('clear-cache', help='Clear the local cache')
    subparsers.add_parser('refresh-cache', help='Refresh cache from API')
    subparsers.add_parser('cache-info', help='Show cache statistics')
    
    # Completion command
    comp_parser = subparsers.add_parser('completion', help='Generate shell completion script')
    comp_parser.add_argument('shell', nargs='?', default='bash', 
                            choices=['bash', 'zsh'], help='Shell type')
    
    # Network commands
    net_parser = subparsers.add_parser('networks', help='List all networks')
    
    net_get = subparsers.add_parser('network', help='Get network details')
    net_get.add_argument('network_id', help='Network ID')
    
    net_create = subparsers.add_parser('create-network', help='Create a new network')
    net_create.add_argument('--name', help='Network name', default=None)
    
    # Member commands
    mem_list = subparsers.add_parser('members', help='List all members in a network')
    mem_list.add_argument('network_id', help='Network ID')
    
    mem_get = subparsers.add_parser('member', help='Get member details')
    mem_get.add_argument('network_id', help='Network ID')
    mem_get.add_argument('member_id', help='Member/Node ID')
    
    mem_auth = subparsers.add_parser('authorize', help='Authorize a member')
    mem_auth.add_argument('network_id', help='Network ID')
    mem_auth.add_argument('member_id', help='Member/Node ID')
    
    mem_deauth = subparsers.add_parser('deauthorize', help='Deauthorize a member')
    mem_deauth.add_argument('network_id', help='Network ID')
    mem_deauth.add_argument('member_id', help='Member/Node ID')
    
    return parser.parse_args()


def main():
    args = parse_args()
    
    if not args.command:
        print("No command specified. Use --help for usage information.")
        return
    
    # Handle commands that don't need API client
    if args.command == 'completion':
        generate_completion(args.shell)
        return
    
    if args.command == 'clear-cache':
        clear_cache()
        return
    
    if args.command == 'cache-info':
        show_cache_info()
        return
    
    # Commands that need API client
    try:
        client = ZeroTierClient()
    except ValueError as e:
        print(f"Error: {e}")
        return
    
    use_cache = not args.no_cache
    
    # Route to appropriate command handler
    if args.command == 'status':
        get_status(client)
    elif args.command == 'refresh-cache':
        refresh_cache(client)
    elif args.command == 'networks':
        list_networks(client, use_cache=use_cache)
    elif args.command == 'network':
        get_network(client, args.network_id)
    elif args.command == 'create-network':
        create_network(client, args.name)
    elif args.command == 'members':
        list_members(client, args.network_id, use_cache=use_cache)
    elif args.command == 'member':
        get_member(client, args.network_id, args.member_id)
    elif args.command == 'authorize':
        authorize_member(client, args.network_id, args.member_id)
    elif args.command == 'deauthorize':
        deauthorize_member(client, args.network_id, args.member_id)
    else:
        print(f"Unknown command: {args.command}")


if __name__ == "__main__":
    main()
