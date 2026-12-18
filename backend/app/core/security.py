from __future__ import annotations

from dataclasses import dataclass
from fastapi import Header


@dataclass(frozen=True)
class SecurityContext:
    user_id: str
    tenant_id: str
    role: str
    employee_level: str
    department_id: str
    department_name: str


async def get_security_context(
    x_user_id: str = Header(default='u1001'),
    x_tenant_id: str = Header(default='tenant-demo'),
    x_user_role: str = Header(default='employee'),
    x_employee_level: str = Header(default='P6'),
    x_department_id: str = Header(default='dept-sales'),
    x_department_name: str = Header(default='销售部'),
) -> SecurityContext:
    return SecurityContext(
        user_id=x_user_id,
        tenant_id=x_tenant_id,
        role=x_user_role,
        employee_level=x_employee_level,
        department_id=x_department_id,
        department_name=x_department_name,
    )
