"""
NextPy Security Module
Provides XSS protection and input sanitization
"""

import html
import re
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse
from markupsafe import Markup, escape


class SecurityManager:
    """Manages security features for NextPy applications"""
    
    @staticmethod
    def sanitize_html(content: str) -> str:
        """
        Sanitize HTML content to prevent XSS attacks
        
        Args:
            content: Raw HTML content
            
        Returns:
            Sanitized HTML content
        """
        if not content:
            return ""
        
        # HTML escape the content
        sanitized = html.escape(content)
        
        # Remove potentially dangerous attributes
        dangerous_patterns = [
            r'on\w+\s*=',  # Event handlers
            r'javascript\s*:',  # JavaScript URLs
            r'data\s*:',  # Data URLs
            r'vbscript\s*:',  # VBScript URLs
        ]
        
        for pattern in dangerous_patterns:
            sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    @staticmethod
    def sanitize_jsx_props(props: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize JSX props to prevent XSS
        
        Args:
            props: Raw JSX props
            
        Returns:
            Sanitized props
        """
        sanitized = {}
        
        for key, value in props.items():
            # Skip dangerous attribute names
            if key.lower().startswith('on'):
                continue
            
            # Sanitize string values
            if isinstance(value, str):
                sanitized[key] = SecurityManager.sanitize_html(value)
            # Recursively sanitize nested objects
            elif isinstance(value, dict):
                sanitized[key] = SecurityManager.sanitize_jsx_props(value)
            # Sanitize lists
            elif isinstance(value, list):
                sanitized[key] = [
                    SecurityManager.sanitize_html(item) if isinstance(item, str) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized
    
    @staticmethod
    def sanitize_rich_html(content: str) -> str:
        """Conservatively sanitize rich HTML while keeping harmless markup.

        This is intended for content that must render HTML (blog bodies, CMS
        fields).  It removes script-capable elements, event handlers and
        dangerous URL schemes.  For plain user input prefer ``sanitize_html``
        which escapes everything.
        """
        if not content:
            return ""

        sanitized = str(content)
        blocked_tags = (
            'script', 'iframe', 'object', 'embed', 'link', 'meta', 'base',
            'form', 'input', 'button', 'textarea', 'select', 'option',
            'svg', 'math',
        )
        for tag in blocked_tags:
            sanitized = re.sub(
                rf'<\s*/?\s*{tag}\b[^>]*>', '', sanitized, flags=re.IGNORECASE
            )
        sanitized = re.sub(
            r'\s+on[a-zA-Z0-9_-]+\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)',
            '', sanitized, flags=re.IGNORECASE,
        )
        sanitized = re.sub(
            r'(href|src|action|formaction|xlink:href)\s*=\s*(["\'])\s*'
            r'(?:javascript|vbscript|data):[^"\']*\2',
            r'\1="#"', sanitized, flags=re.IGNORECASE,
        )
        return sanitized

    @staticmethod
    def validate_url(url: str) -> bool:
        """
        Validate URL to prevent malicious URLs
        
        Args:
            url: URL to validate
            
        Returns:
            True if URL is safe, False otherwise
        """
        if not url:
            return False
        
        # Block dangerous protocols
        dangerous_protocols = [
            'javascript:',
            'vbscript:',
            'data:',
            'file:',
            'ftp:',
        ]
        
        url_lower = url.lower()
        for protocol in dangerous_protocols:
            if url_lower.startswith(protocol):
                return False
        
        # Allow only http, https, and relative URLs
        allowed_protocols = ['http://', 'https://', '/', './', '../']
        
        for protocol in allowed_protocols:
            if url_lower.startswith(protocol):
                return True
        
        return False
    
    @staticmethod
    def sanitize_css(css: str) -> str:
        """
        Sanitize CSS to prevent CSS injection
        
        Args:
            css: Raw CSS content
            
        Returns:
            Sanitized CSS content
        """
        if not css:
            return ""
        
        # Remove dangerous CSS constructs
        dangerous_patterns = [
            r'javascript\s*:',
            r'expression\s*\(',
            r'@import\s+',
            r'binding\s*:',
        ]
        
        sanitized = css
        for pattern in dangerous_patterns:
            sanitized = re.sub(pattern, '', sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    @staticmethod
    def validate_file_upload(filename: str, content_type: str) -> bool:
        """
        Validate file uploads to prevent malicious files
        
        Args:
            filename: Uploaded file name
            content_type: File content type
            
        Returns:
            True if file is safe, False otherwise
        """
        if not filename:
            return False
        
        # Check for dangerous file extensions
        dangerous_extensions = [
            '.exe', '.bat', '.cmd', '.com', '.pif', '.scr',
            '.vbs', '.js', '.jar', '.app', '.deb', '.rpm',
            '.dmg', '.pkg', '.msi', '.php', '.asp', '.jsp'
        ]
        
        filename_lower = filename.lower()
        for ext in dangerous_extensions:
            if filename_lower.endswith(ext):
                return False
        
        # Check content type
        allowed_content_types = [
            'image/', 'text/', 'application/json', 'application/xml',
            'application/pdf', 'application/msword', 'application/vnd'
        ]
        
        content_type_lower = content_type.lower()
        for allowed in allowed_content_types:
            if content_type_lower.startswith(allowed):
                return True
        
        return False
    
    @staticmethod
    def create_csp_header() -> str:
        """
        Create Content Security Policy header
        
        Returns:
            CSP header string
        """
        csp_directives = [
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'",
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data: https:",
            "font-src 'self' data:",
            "connect-src 'self' ws://localhost:* ws://127.0.0.1:*",
            "frame-src 'self'",
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            "frame-ancestors 'none'",
            "upgrade-insecure-requests"
        ]
        
        return '; '.join(csp_directives)

    @staticmethod
    def is_trusted_origin(
        origin: Optional[str],
        request_host: str,
        allowed_origins: Optional[List[str]] = None,
    ) -> bool:
        """Validate an Origin/Referer value for same-origin or allowlisted use."""
        if not origin:
            return False
        try:
            parsed = urlparse(origin)
        except Exception:
            return False
        if not parsed.scheme or not parsed.netloc:
            return False
        if parsed.netloc == request_host:
            return True
        normalized = f"{parsed.scheme}://{parsed.netloc}"
        for allowed in (allowed_origins or []):
            if allowed and normalized == allowed.rstrip('/'):
                return True
        return False


# Global security manager instance
security_manager = SecurityManager()


def sanitize_input(data: Any) -> Any:
    """
    Sanitize input data recursively
    
    Args:
        data: Input data to sanitize
        
    Returns:
        Sanitized data
    """
    if isinstance(data, str):
        return security_manager.sanitize_html(data)
    elif isinstance(data, dict):
        return {k: sanitize_input(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_input(item) for item in data]
    else:
        return data


def safe_html(content: str) -> Markup:
    """
    Return safe HTML content with XSS protection
    
    Args:
        content: HTML content
        
    Returns:
        Safe Markup object
    """
    sanitized = security_manager.sanitize_html(content)
    return Markup(sanitized)


def validate_and_sanitize_props(props: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate and sanitize JSX props
    
    Args:
        props: JSX props to validate
        
    Returns:
        Sanitized props
    """
    return security_manager.sanitize_jsx_props(props)


# ---------------------------------------------------------------------------
# CSRF protection — stateless HMAC tokens bound to the session cookie
# ---------------------------------------------------------------------------

import hashlib
import hmac as _hmac
import os as _os

CSRF_HEADER = "x-csrf-token"
CSRF_FORM_FIELD = "csrf_token"


def _csrf_secret() -> str:
    try:
        from nextpy.config import settings
        return settings.get("jwt_secret", "change-me")
    except Exception:
        return _os.getenv("NEXTPY_SECRET_KEY", "change-me")


def csrf_token_for(session_id: str) -> str:
    """Derive the CSRF token for a session id (HMAC-SHA256)."""
    return _hmac.new(
        _csrf_secret().encode(), session_id.encode(), hashlib.sha256
    ).hexdigest()


def verify_csrf(request) -> bool:
    """Return True when the request is CSRF-safe.

    Rules:
      * No session cookie → safe (nothing to forge against).
      * Non-form content types (JSON, etc.) → safe: browsers must preflight
        them, and CORS is not enabled by default.
      * Form POSTs (multipart / urlencoded) with a session cookie must carry
        the token in the ``X-CSRF-Token`` header or ``csrf_token`` field.
    """
    session_id = request.cookies.get("nextpy_session")
    if not session_id:
        return True

    content_type = request.headers.get("content-type", "")
    if not (
        content_type.startswith("multipart/form-data")
        or content_type.startswith("application/x-www-form-urlencoded")
    ):
        return True

    token = request.headers.get(CSRF_HEADER, "")
    expected = csrf_token_for(session_id)
    return bool(token) and _hmac.compare_digest(token, expected)
