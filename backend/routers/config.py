"""
Configuration/Environment variables API router.
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
import os
from pathlib import Path

router = APIRouter(prefix="/api/config", tags=["config"])


class EnvVarUpdate(BaseModel):
    """Environment variable update model."""
    key: str
    value: str


class EnvVarsUpdate(BaseModel):
    """Multiple environment variables update model."""
    variables: Dict[str, str]


def _get_env_file_path() -> Path:
    """Get the path to the .env file."""
    return Path(__file__).parent.parent.parent / ".env"


def _read_env_file() -> Dict[str, str]:
    """Read all variables from .env file."""
    env_path = _get_env_file_path()
    env_vars = {}
    
    if not env_path.exists():
        return env_vars
    
    with open(env_path, 'r') as f:
        for line in f:
            line = line.strip()
            # Skip comments and empty lines
            if not line or line.startswith('#'):
                continue
            
            # Parse key=value
            if '=' in line:
                key, value = line.split('=', 1)
                env_vars[key.strip()] = value.strip()
    
    return env_vars


def _write_env_file(env_vars: Dict[str, str]):
    """Write variables to .env file."""
    env_path = _get_env_file_path()
    
    # Read the original file to preserve comments and structure
    original_lines = []
    if env_path.exists():
        with open(env_path, 'r') as f:
            original_lines = f.readlines()
    
    # Build new content
    new_lines = []
    processed_keys = set()
    
    for line in original_lines:
        stripped = line.strip()
        
        # Keep comments and empty lines
        if not stripped or stripped.startswith('#'):
            new_lines.append(line)
            continue
        
        # Update existing variables
        if '=' in stripped:
            key = stripped.split('=', 1)[0].strip()
            if key in env_vars:
                new_lines.append(f"{key}={env_vars[key]}\n")
                processed_keys.add(key)
            else:
                new_lines.append(line)
    
    # Add any new variables at the end
    for key, value in env_vars.items():
        if key not in processed_keys:
            new_lines.append(f"{key}={value}\n")
    
    # Write back to file
    with open(env_path, 'w') as f:
        f.writelines(new_lines)


@router.get("")
async def get_env_vars():
    """Get all environment variables (excluding sensitive ones in display)."""
    env_vars = _read_env_file()
    
    # Create a safe copy for display
    safe_vars = {}
    sensitive_keys = ['PASSWORD', 'SECRET', 'TOKEN', 'KEY', 'CREDENTIAL']
    
    for key, value in env_vars.items():
        # Mask sensitive values
        if any(sensitive in key.upper() for sensitive in sensitive_keys):
            if value and value != "":
                safe_vars[key] = "********"
            else:
                safe_vars[key] = ""
        else:
            safe_vars[key] = value
    
    return {
        "variables": safe_vars,
        "file_path": str(_get_env_file_path())
    }


@router.get("/{key}")
async def get_env_var(key: str):
    """Get a specific environment variable."""
    env_vars = _read_env_file()
    
    if key not in env_vars:
        raise HTTPException(status_code=404, detail=f"Environment variable '{key}' not found")
    
    value = env_vars[key]
    
    # Mask sensitive values
    sensitive_keys = ['PASSWORD', 'SECRET', 'TOKEN', 'KEY', 'CREDENTIAL']
    if any(sensitive in key.upper() for sensitive in sensitive_keys):
        if value and value != "":
            value = "********"
    
    return {
        "key": key,
        "value": value
    }


@router.post("/update")
async def update_env_var(update: EnvVarUpdate):
    """Update a single environment variable."""
    try:
        # Read current variables
        env_vars = _read_env_file()
        
        # Update the variable
        env_vars[update.key] = update.value
        
        # Write back to file
        _write_env_file(env_vars)
        
        # Update the running environment
        os.environ[update.key] = update.value
        
        return {
            "success": True,
            "message": f"Environment variable '{update.key}' updated successfully",
            "restart_required": True
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating environment variable: {str(e)}")


@router.post("/update-multiple")
async def update_multiple_env_vars(update: EnvVarsUpdate):
    """Update multiple environment variables at once."""
    try:
        # Read current variables
        env_vars = _read_env_file()
        
        # Update all provided variables
        for key, value in update.variables.items():
            env_vars[key] = value
            os.environ[key] = value
        
        # Write back to file
        _write_env_file(env_vars)
        
        return {
            "success": True,
            "message": f"Updated {len(update.variables)} environment variables successfully",
            "restart_required": True
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating environment variables: {str(e)}")


@router.post("/reload")
async def reload_config():
    """
    Reload configuration from .env file.
    Note: This updates os.environ but requires app restart for backend.config.settings to update.
    """
    try:
        env_vars = _read_env_file()
        
        # Update environment variables
        for key, value in env_vars.items():
            os.environ[key] = value
        
        return {
            "success": True,
            "message": "Configuration reloaded from .env file",
            "restart_required": True,
            "note": "Backend restart required for changes to take full effect"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reloading configuration: {str(e)}")


