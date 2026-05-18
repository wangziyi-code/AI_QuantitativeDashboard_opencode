"""Seed script: create default roles and test users.

Run with: python -m scripts.seed
"""

import asyncio
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_password_hash
from app.core.config import settings
from app.db.session import async_session_factory, engine, Base
from app.db.models.user import User, Role, user_roles


# 8 roles per PRD
ROLES = [
    ("cio", "CIO / 投资负责人", "管理层用户，看整体收益、风险、策略表现"),
    ("fund_manager", "基金经理", "组合负责人，看持仓、风险、调仓建议"),
    ("researcher", "基本面研究员", "研究资产和行业，看财报、新闻、估值"),
    ("quant_researcher", "量化研究员", "研究因子和策略，建因子、跑回测"),
    ("risk", "风控人员", "风险控制，看风险指标、限额、预警"),
    ("compliance", "合规人员", "合规审计，看审计日志、AI输出留痕"),
    ("data_engineer", "数据工程师", "数据维护，管数据接入、质量和任务"),
    ("admin", "系统管理员", "系统配置，管用户、角色、权限、系统参数"),
]

# Test users: one per role
TEST_USERS = [
    ("admin@test.com", "管理员", "admin"),
    ("cio@test.com", "投资总监", "cio"),
    ("fm@test.com", "基金经理张三", "fund_manager"),
    ("researcher@test.com", "研究员李四", "researcher"),
    ("quant@test.com", "量化王五", "quant_researcher"),
    ("risk@test.com", "风控赵六", "risk"),
    ("compliance@test.com", "合规钱七", "compliance"),
    ("data@test.com", "数据孙八", "data_engineer"),
]

DEFAULT_PASSWORD = "Test1234!"


async def seed():
    async with async_session_factory() as db:
        # Create roles
        role_map: dict[str, Role] = {}
        for code, name, desc in ROLES:
            result = await db.execute(select(Role).where(Role.role_code == code))
            role = result.scalar_one_or_none()
            if role is None:
                role = Role(role_code=code, role_name=name, description=desc)
                db.add(role)
                print(f"  Created role: {code}")
            role_map[code] = role

        await db.commit()

        # Refresh role objects
        for code in role_map:
            await db.refresh(role_map[code])

        # Create test users
        for email, name, role_code in TEST_USERS:
            result = await db.execute(select(User).where(User.email == email))
            user = result.scalar_one_or_none()
            if user is None:
                user = User(
                    email=email,
                    name=name,
                    password_hash=get_password_hash(DEFAULT_PASSWORD),
                    status="active",
                )
                db.add(user)
                await db.flush()
                user.roles.append(role_map[role_code])
                print(f"  Created user: {email} ({role_code})")
            else:
                print(f"  User already exists: {email}")

        await db.commit()

    print("\nSeed complete!")
    print(f"  Default password: {DEFAULT_PASSWORD}")
    print(f"  Admin login: admin@test.com / {DEFAULT_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(seed())
