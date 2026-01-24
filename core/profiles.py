"""
Profile Manager for PNG to SVG Converter
========================================
Handles saving and loading of user conversion profiles.
"""

import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import asdict
import os

from .converter import ConversionSettings, TurnPolicy, OutputMode


class ProfileManager:
    """Manages user profiles for conversion settings."""
    
    DEFAULT_PROFILE_DIR_NAME = "profiles"
    PROFILE_EXTENSION = ".json"
    
    def __init__(self, profile_dir: Optional[Path] = None):
        """Initialize the profile manager."""
        if profile_dir:
            self.profile_dir = Path(profile_dir)
        else:
            self.profile_dir = self._get_default_profile_dir()
        
        self.profile_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_default_profile_dir(self) -> Path:
        """Get the default profile directory."""
        import sys

        # Handle standalone executable case (PyInstaller)
        if getattr(sys, 'frozen', False):
            # Running as compiled executable
            exec_dir = Path(sys.executable).parent
            profile_dir = exec_dir / self.DEFAULT_PROFILE_DIR_NAME
        else:
            # Running as script
            possible_paths = [
                Path(__file__).parent.parent / self.DEFAULT_PROFILE_DIR_NAME,
                Path.home() / ".png2svg" / self.DEFAULT_PROFILE_DIR_NAME,
                Path.cwd() / self.DEFAULT_PROFILE_DIR_NAME,
            ]

            for path in possible_paths:
                try:
                    path.mkdir(parents=True, exist_ok=True)
                    return path
                except Exception:
                    continue

            profile_dir = Path.home() / ".png2svg" / self.DEFAULT_PROFILE_DIR_NAME

        profile_dir.mkdir(parents=True, exist_ok=True)
        return profile_dir
    
    def _settings_to_dict(self, settings: ConversionSettings) -> Dict[str, Any]:
        """Convert ConversionSettings to a JSON-serializable dictionary."""
        return {
            "threshold": settings.threshold,
            "invert": settings.invert,
            "blur_radius": settings.blur_radius,
            "denoise": settings.denoise,
            "turdsize": settings.turdsize,
            "turnpolicy": settings.turnpolicy.value,
            "alphamax": settings.alphamax,
            "opticurve": settings.opticurve,
            "opttolerance": settings.opttolerance,
            "output_mode": settings.output_mode.value,
            "stroke_width": settings.stroke_width,
            "scale": settings.scale,
            "flat": settings.flat,
            "tight_bounds": settings.tight_bounds,
            "preserve_aspect": settings.preserve_aspect,
            "unit": settings.unit,
        }
    
    def _dict_to_settings(self, data: Dict[str, Any]) -> ConversionSettings:
        """Convert a dictionary to ConversionSettings."""
        turnpolicy = TurnPolicy(data.get("turnpolicy", "minority"))
        output_mode = OutputMode(data.get("output_mode", "fill"))
        
        return ConversionSettings(
            threshold=data.get("threshold", 128),
            invert=data.get("invert", False),
            blur_radius=data.get("blur_radius", 0.0),
            denoise=data.get("denoise", False),
            turdsize=data.get("turdsize", 2),
            turnpolicy=turnpolicy,
            alphamax=data.get("alphamax", 1.0),
            opticurve=data.get("opticurve", True),
            opttolerance=data.get("opttolerance", 0.2),
            output_mode=output_mode,
            stroke_width=data.get("stroke_width", 1.0),
            scale=data.get("scale", 1.0),
            flat=data.get("flat", False),
            tight_bounds=data.get("tight_bounds", False),
            preserve_aspect=data.get("preserve_aspect", True),
            unit=data.get("unit", "px"),
        )
    
    def save_profile(
        self,
        name: str,
        settings: ConversionSettings,
        description: str = ""
    ) -> Tuple[bool, str]:
        """Save a profile to disk."""
        safe_name = self._sanitize_filename(name)
        if not safe_name:
            return False, "Invalid profile name"
        
        profile_path = self.profile_dir / f"{safe_name}{self.PROFILE_EXTENSION}"
        
        try:
            profile_data = {
                "name": name,
                "description": description,
                "version": "1.0",
                "settings": self._settings_to_dict(settings),
            }
            
            with open(profile_path, 'w', encoding='utf-8') as f:
                json.dump(profile_data, f, indent=2, ensure_ascii=False)
            
            return True, f"Profile '{name}' saved successfully"
            
        except Exception as e:
            return False, f"Failed to save profile: {str(e)}"
    
    def load_profile(self, name: str) -> Tuple[Optional[ConversionSettings], str]:
        """Load a profile from disk."""
        safe_name = self._sanitize_filename(name)
        profile_path = self.profile_dir / f"{safe_name}{self.PROFILE_EXTENSION}"
        
        if not profile_path.exists():
            return None, f"Profile '{name}' not found"
        
        try:
            with open(profile_path, 'r', encoding='utf-8') as f:
                profile_data = json.load(f)
            
            settings = self._dict_to_settings(profile_data.get("settings", {}))
            return settings, f"Profile '{name}' loaded successfully"
            
        except json.JSONDecodeError as e:
            return None, f"Invalid profile format: {str(e)}"
        except Exception as e:
            return None, f"Failed to load profile: {str(e)}"
    
    def delete_profile(self, name: str) -> Tuple[bool, str]:
        """Delete a profile from disk."""
        safe_name = self._sanitize_filename(name)
        profile_path = self.profile_dir / f"{safe_name}{self.PROFILE_EXTENSION}"
        
        if not profile_path.exists():
            return False, f"Profile '{name}' not found"
        
        try:
            profile_path.unlink()
            return True, f"Profile '{name}' deleted successfully"
        except Exception as e:
            return False, f"Failed to delete profile: {str(e)}"
    
    def list_profiles(self) -> List[Dict[str, str]]:
        """List all available profiles."""
        profiles = []
        
        try:
            for profile_path in self.profile_dir.glob(f"*{self.PROFILE_EXTENSION}"):
                try:
                    with open(profile_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    
                    profiles.append({
                        "name": data.get("name", profile_path.stem),
                        "description": data.get("description", ""),
                        "filename": profile_path.name,
                    })
                except Exception:
                    profiles.append({
                        "name": profile_path.stem,
                        "description": "(Unable to read profile)",
                        "filename": profile_path.name,
                    })
        except Exception:
            pass
        
        profiles.sort(key=lambda x: x["name"].lower())
        return profiles
    
    def get_profile_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a profile."""
        safe_name = self._sanitize_filename(name)
        profile_path = self.profile_dir / f"{safe_name}{self.PROFILE_EXTENSION}"
        
        if not profile_path.exists():
            return None
        
        try:
            with open(profile_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None
    
    def profile_exists(self, name: str) -> bool:
        """Check if a profile exists."""
        safe_name = self._sanitize_filename(name)
        profile_path = self.profile_dir / f"{safe_name}{self.PROFILE_EXTENSION}"
        return profile_path.exists()
    
    def _sanitize_filename(self, name: str) -> str:
        """Sanitize a profile name to be used as a filename."""
        invalid_chars = '<>:"/\\|?*'
        sanitized = name.strip()
        
        for char in invalid_chars:
            sanitized = sanitized.replace(char, '_')
        
        sanitized = sanitized.strip('. ')
        
        max_length = 100
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized
    
    def get_profile_directory(self) -> Path:
        """Get the current profile directory path."""
        return self.profile_dir


# Built-in preset profiles
BUILTIN_PROFILES = {
    "Inkscape Quality": {
        "description": "Matches Inkscape's default trace settings - recommended for most icons",
        "settings": ConversionSettings.inkscape_quality(),
    },
    "High Quality": {
        "description": "Maximum smoothness for detailed icons with smooth curves",
        "settings": ConversionSettings.high_quality(),
    },
    "Sharp Edges": {
        "description": "Preserves angular corners for geometric icons",
        "settings": ConversionSettings.sharp_edges(),
    },
}
