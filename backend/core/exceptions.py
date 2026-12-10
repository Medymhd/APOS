"""
APOS Custom Exceptions
"""

from fastapi import status


class APOSException(Exception):
    """Base exception for APOS"""
    
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: dict = None,
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(APOSException):
    """Resource not found"""
    
    def __init__(self, resource: str, resource_id: str = None):
        message = f"{resource} not found"
        if resource_id:
            message += f": {resource_id}"
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ValidationException(APOSException):
    """Validation error"""
    
    def __init__(self, message: str, field: str = None):
        details = {"field": field} if field else {}
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details,
        )


class UnauthorizedException(APOSException):
    """Unauthorized access"""
    
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class ForbiddenException(APOSException):
    """Forbidden access"""
    
    def __init__(self, message: str = "Forbidden"):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
        )


class ExternalServiceException(APOSException):
    """External service failure"""
    
    def __init__(self, service: str, message: str = None):
        msg = f"External service error: {service}"
        if message:
            msg += f" - {message}"
        super().__init__(
            message=msg,
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"service": service},
        )


class A2AAgentException(APOSException):
    """A2A agent related errors"""
    
    def __init__(self, agent_id: str, message: str):
        super().__init__(
            message=f"A2A Agent {agent_id}: {message}",
            status_code=status.HTTP_502_BAD_GATEWAY,
            details={"agent_id": agent_id},
        )


class SwarmConsensusException(APOSException):
    """Swarm consensus failure"""
    
    def __init__(self, message: str):
        super().__init__(
            message=f"Swarm consensus failed: {message}",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
