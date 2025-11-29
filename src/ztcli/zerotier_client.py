"""ZeroTier Central API Client

A comprehensive Python client for the ZeroTier Central API.
Based on the ZeroTier Central API v1 OpenAPI specification.
"""

import os
import requests
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv


class ZeroTierAPIError(Exception):
    """Base exception for ZeroTier API errors"""
    pass


class ZeroTierClient:
    """Client for interacting with the ZeroTier Central API
    
    All API requests require an API token which should be set in the
    ZT_API_KEY environment variable or passed to the constructor.
    
    Rate Limits:
    - Paid users: 100 requests/second
    - Free users: 20 requests/second
    """
    
    BASE_URL = "https://api.zerotier.com/api/v1"
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize the ZeroTier client
        
        Args:
            api_key: API token for authentication. If not provided, 
                    will attempt to load from ZT_API_KEY environment variable.
        """
        load_dotenv()
        self.api_key = api_key or os.getenv('ZT_API_KEY')
        if not self.api_key:
            raise ValueError(
                "API key is required. Set ZT_API_KEY environment variable "
                "or pass api_key parameter."
            )
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'token {self.api_key}',
            'Content-Type': 'application/json'
        })
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Any:
        """Make an API request
        
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: API endpoint path
            **kwargs: Additional arguments to pass to requests
            
        Returns:
            Response data as JSON
            
        Raises:
            ZeroTierAPIError: If the request fails
        """
        url = f"{self.BASE_URL}{endpoint}"
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            
            # DELETE requests may return empty responses
            if response.status_code == 200 and response.text:
                return response.json()
            return None
            
        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP {e.response.status_code}: {e.response.reason}"
            if e.response.text:
                try:
                    error_data = e.response.json()
                    error_msg += f" - {error_data}"
                except:
                    error_msg += f" - {e.response.text}"
            raise ZeroTierAPIError(error_msg) from e
        except requests.exceptions.RequestException as e:
            raise ZeroTierAPIError(f"Request failed: {str(e)}") from e
    
    # ============================================================
    # Utility Endpoints
    # ============================================================
    
    def get_status(self) -> Dict[str, Any]:
        """Get the overall status of the account tied to the API token
        
        Returns:
            Status information including user details and server info
        """
        return self._request('GET', '/status')
    
    def get_random_token(self) -> Dict[str, str]:
        """Get a random 32 character token
        
        Used by the web UI to generate API keys.
        
        Returns:
            Dictionary with 'token' and 'hex' keys
        """
        return self._request('GET', '/randomToken')
    
    # ============================================================
    # Network Endpoints
    # ============================================================
    
    def list_networks(self) -> List[Dict[str, Any]]:
        """Get a list of all networks you have access to
        
        Returns:
            List of network objects
        """
        return self._request('GET', '/network')
    
    def create_network(self, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Create a new network
        
        Args:
            config: Optional network configuration. Pass empty dict {} for defaults.
            
        Returns:
            The created network object
        """
        return self._request('POST', '/network', json=config or {})
    
    def get_network(self, network_id: str) -> Dict[str, Any]:
        """Get a network by ID
        
        Args:
            network_id: Network ID (e.g., '8056c2e21c000001')
            
        Returns:
            Network object
        """
        return self._request('GET', f'/network/{network_id}')
    
    def update_network(self, network_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Update network configuration
        
        Args:
            network_id: Network ID
            config: Network configuration object
            
        Returns:
            Updated network object
        """
        return self._request('POST', f'/network/{network_id}', json=config)
    
    def delete_network(self, network_id: str) -> None:
        """Delete a network
        
        Args:
            network_id: Network ID to delete
        """
        return self._request('DELETE', f'/network/{network_id}')
    
    # ============================================================
    # Network Member Endpoints
    # ============================================================
    
    def list_network_members(self, network_id: str) -> List[Dict[str, Any]]:
        """Get a list of all members on a network
        
        Args:
            network_id: Network ID
            
        Returns:
            List of member objects
        """
        return self._request('GET', f'/network/{network_id}/member')
    
    def get_network_member(self, network_id: str, member_id: str) -> Dict[str, Any]:
        """Get an individual member on a network
        
        Args:
            network_id: Network ID
            member_id: Member/Node ID (10 digit identifier)
            
        Returns:
            Member object
        """
        return self._request('GET', f'/network/{network_id}/member/{member_id}')
    
    def update_network_member(
        self, 
        network_id: str, 
        member_id: str, 
        config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Modify a network member
        
        Args:
            network_id: Network ID
            member_id: Member/Node ID
            config: Member configuration object
            
        Returns:
            Updated member object
        """
        return self._request('POST', f'/network/{network_id}/member/{member_id}', json=config)
    
    def authorize_member(self, network_id: str, member_id: str) -> Dict[str, Any]:
        """Authorize a member on a network
        
        Args:
            network_id: Network ID
            member_id: Member/Node ID
            
        Returns:
            Updated member object
        """
        return self.update_network_member(
            network_id, 
            member_id, 
            {'config': {'authorized': True}}
        )
    
    def deauthorize_member(self, network_id: str, member_id: str) -> Dict[str, Any]:
        """Deauthorize a member on a network
        
        Args:
            network_id: Network ID
            member_id: Member/Node ID
            
        Returns:
            Updated member object
        """
        return self.update_network_member(
            network_id, 
            member_id, 
            {'config': {'authorized': False}}
        )
    
    def delete_network_member(self, network_id: str, member_id: str) -> None:
        """Delete a network member
        
        Args:
            network_id: Network ID
            member_id: Member/Node ID to delete
        """
        return self._request('DELETE', f'/network/{network_id}/member/{member_id}')
    
    # ============================================================
    # User Endpoints
    # ============================================================
    
    def get_user(self, user_id: str) -> Dict[str, Any]:
        """Get user record
        
        Args:
            user_id: User ID (UUID format)
            
        Returns:
            User object
        """
        return self._request('GET', f'/user/{user_id}')
    
    def update_user(self, user_id: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """Update user record (SMS number or Display Name only)
        
        Args:
            user_id: User ID
            config: User configuration (displayName, smsNumber)
            
        Returns:
            Updated user object
        """
        return self._request('POST', f'/user/{user_id}', json=config)
    
    def delete_user(self, user_id: str) -> None:
        """Delete user and all associated networks
        
        WARNING: This is not reversible. Delete at your own risk.
        
        Args:
            user_id: User ID to delete
        """
        return self._request('DELETE', f'/user/{user_id}')
    
    def add_api_token(self, user_id: str, token_name: str, token: str) -> Dict[str, Any]:
        """Add an API token for a user
        
        Args:
            user_id: User ID
            token_name: Name for the token
            token: Token value (minimum 32 characters)
            
        Returns:
            API token object
        """
        return self._request('POST', f'/user/{user_id}/token', json={
            'tokenName': token_name,
            'token': token
        })
    
    def delete_api_token(self, user_id: str, token_name: str) -> None:
        """Delete an API token
        
        Args:
            user_id: User ID
            token_name: Name of token to delete
        """
        return self._request('DELETE', f'/user/{user_id}/token/{token_name}')
    
    # ============================================================
    # Organization Endpoints
    # ============================================================
    
    def get_organization(self) -> Dict[str, Any]:
        """Get the current user's organization
        
        Note: Organizations require a paid account
        
        Returns:
            Organization object
        """
        return self._request('GET', '/org')
    
    def get_organization_by_id(self, org_id: str) -> Dict[str, Any]:
        """Get organization by ID
        
        Args:
            org_id: Organization ID (UUID format)
            
        Returns:
            Organization object
        """
        return self._request('GET', f'/org/{org_id}')
    
    def get_organization_members(self, org_id: str) -> List[Dict[str, Any]]:
        """Get list of organization members
        
        Args:
            org_id: Organization ID
            
        Returns:
            List of organization member objects
        """
        return self._request('GET', f'/org/{org_id}/user')
    
    def list_organization_invitations(self) -> List[Dict[str, Any]]:
        """Get list of organization invitations
        
        Returns:
            List of organization invitation objects
        """
        return self._request('GET', '/org-invitation')
    
    def invite_user_to_organization(self, email: str, org_id: Optional[str] = None) -> Dict[str, Any]:
        """Invite a user to your organization by email
        
        Args:
            email: Email address to invite
            org_id: Optional organization ID
            
        Returns:
            Organization invitation object
        """
        data = {'email': email}
        if org_id:
            data['orgId'] = org_id
        return self._request('POST', '/org-invitation', json=data)
    
    def get_organization_invitation(self, invite_id: str) -> Dict[str, Any]:
        """Get organization invitation
        
        Args:
            invite_id: Invitation ID (UUID format)
            
        Returns:
            Organization invitation object
        """
        return self._request('GET', f'/org-invitation/{invite_id}')
    
    def accept_organization_invitation(self, invite_id: str) -> Dict[str, Any]:
        """Accept organization invitation
        
        Args:
            invite_id: Invitation ID
            
        Returns:
            Updated invitation object
        """
        return self._request('POST', f'/org-invitation/{invite_id}')
    
    def decline_organization_invitation(self, invite_id: str) -> None:
        """Decline organization invitation
        
        Args:
            invite_id: Invitation ID to decline
        """
        return self._request('DELETE', f'/org-invitation/{invite_id}')
