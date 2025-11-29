"""SQLite cache for ZeroTier API responses

Stores network and member data for fast command-line completions.
"""

import sqlite3
import json
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta


class ZeroTierCache:
    """SQLite cache for ZeroTier API data"""
    
    # Cache TTL in seconds (5 minutes default)
    DEFAULT_TTL = 300
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize the cache
        
        Args:
            db_path: Path to SQLite database. If None, uses ~/.cache/ztcli/cache.db
        """
        if db_path is None:
            cache_dir = Path.home() / '.cache' / 'ztcli'
            cache_dir.mkdir(parents=True, exist_ok=True)
            db_path = str(cache_dir / 'cache.db')
        
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
    
    def _init_schema(self):
        """Initialize the database schema"""
        cursor = self.conn.cursor()
        
        # Networks table - stores basic network info for completions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS networks (
                network_id TEXT PRIMARY KEY,
                name TEXT,
                description TEXT,
                private INTEGER,
                member_count INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Members table - stores basic member info for completions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS members (
                member_id TEXT,
                network_id TEXT,
                node_id TEXT,
                name TEXT,
                description TEXT,
                authorized INTEGER,
                ip_assignments TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (network_id, node_id),
                FOREIGN KEY (network_id) REFERENCES networks(network_id) ON DELETE CASCADE
            )
        ''')
        
        # Create indexes for faster lookups
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_members_network 
            ON members(network_id)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_networks_updated 
            ON networks(updated_at)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_members_updated 
            ON members(updated_at)
        ''')
        
        self.conn.commit()
    
    def _is_expired(self, updated_at: str, ttl: int = DEFAULT_TTL) -> bool:
        """Check if a cached entry is expired
        
        Args:
            updated_at: ISO format timestamp string
            ttl: Time to live in seconds
            
        Returns:
            True if expired, False otherwise
        """
        try:
            updated = datetime.fromisoformat(updated_at)
            return datetime.now() - updated > timedelta(seconds=ttl)
        except:
            return True
    
    def cache_networks(self, networks: List[Dict[str, Any]]):
        """Cache network data
        
        Args:
            networks: List of network objects from API
        """
        cursor = self.conn.cursor()
        
        for network in networks:
            config = network.get('config', {})
            cursor.execute('''
                INSERT OR REPLACE INTO networks 
                (network_id, name, description, private, member_count, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (
                network.get('id'),
                config.get('name', ''),
                network.get('description', ''),
                1 if config.get('private', True) else 0,
                network.get('totalMemberCount', 0)
            ))
        
        self.conn.commit()
    
    def cache_members(self, network_id: str, members: List[Dict[str, Any]]):
        """Cache member data for a network
        
        Args:
            network_id: Network ID
            members: List of member objects from API
        """
        cursor = self.conn.cursor()
        
        # Clear old members for this network
        cursor.execute('DELETE FROM members WHERE network_id = ?', (network_id,))
        
        for member in members:
            config = member.get('config', {})
            ip_assignments = config.get('ipAssignments', [])
            
            cursor.execute('''
                INSERT INTO members 
                (member_id, network_id, node_id, name, description, authorized, 
                 ip_assignments, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ''', (
                member.get('id'),
                network_id,
                member.get('nodeId'),
                member.get('name', ''),
                member.get('description', ''),
                1 if config.get('authorized', False) else 0,
                json.dumps(ip_assignments)
            ))
        
        self.conn.commit()
    
    def get_networks(self, ttl: int = DEFAULT_TTL) -> Optional[List[Dict[str, Any]]]:
        """Get cached networks if not expired
        
        Args:
            ttl: Time to live in seconds
            
        Returns:
            List of network dicts or None if expired/empty
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM networks ORDER BY name')
        rows = cursor.fetchall()
        
        if not rows:
            return None
        
        # Check if any entry is expired
        for row in rows:
            if self._is_expired(row['updated_at'], ttl):
                return None
        
        return [dict(row) for row in rows]
    
    def get_members(self, network_id: str, ttl: int = DEFAULT_TTL) -> Optional[List[Dict[str, Any]]]:
        """Get cached members for a network if not expired
        
        Args:
            network_id: Network ID
            ttl: Time to live in seconds
            
        Returns:
            List of member dicts or None if expired/empty
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM members 
            WHERE network_id = ? 
            ORDER BY name, node_id
        ''', (network_id,))
        rows = cursor.fetchall()
        
        if not rows:
            return None
        
        # Check if any entry is expired
        for row in rows:
            if self._is_expired(row['updated_at'], ttl):
                return None
        
        # Parse JSON fields
        result = []
        for row in rows:
            member_dict = dict(row)
            member_dict['ip_assignments'] = json.loads(member_dict['ip_assignments'])
            result.append(member_dict)
        
        return result
    
    def get_network_ids(self) -> List[str]:
        """Get list of cached network IDs for completions
        
        Returns:
            List of network IDs
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT network_id FROM networks ORDER BY name')
        return [row[0] for row in cursor.fetchall()]
    
    def get_network_names(self) -> List[str]:
        """Get list of cached network names for completions
        
        Returns:
            List of network names (ID: Name format)
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT network_id, name FROM networks ORDER BY name')
        return [f"{row[0]}: {row[1]}" if row[1] else row[0] for row in cursor.fetchall()]
    
    def get_member_ids(self, network_id: str) -> List[str]:
        """Get list of cached member/node IDs for a network
        
        Args:
            network_id: Network ID
            
        Returns:
            List of node IDs
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT node_id FROM members 
            WHERE network_id = ? 
            ORDER BY name, node_id
        ''', (network_id,))
        return [row[0] for row in cursor.fetchall()]
    
    def clear_network(self, network_id: str):
        """Clear cached data for a specific network
        
        Args:
            network_id: Network ID to clear
        """
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM networks WHERE network_id = ?', (network_id,))
        cursor.execute('DELETE FROM members WHERE network_id = ?', (network_id,))
        self.conn.commit()
    
    def clear_all(self):
        """Clear all cached data"""
        cursor = self.conn.cursor()
        cursor.execute('DELETE FROM members')
        cursor.execute('DELETE FROM networks')
        self.conn.commit()
    
    def close(self):
        """Close the database connection"""
        self.conn.close()
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
