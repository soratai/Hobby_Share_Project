import logging

from sqlalchemy import text

from app.db.session import Base, SessionLocal, engine
from app.models import account  # noqa: F401  注册账号与情侣绑定表
from app.models import audit_log  # noqa: F401  注册操作日志表
from app.models import plan  # noqa: F401  注册目标与每日计划表
from app.models import travel  # noqa: F401  注册旅行、地点、图片与愿望清单表
from app.models.ledger import Category

logger = logging.getLogger(__name__)

SYSTEM_CATEGORIES = [
    # 支出分类
    {"name": "吃饭", "icon": "shop-o", "color": "#FF7A45", "type": "expense", "sort_order": 1},
    {"name": "出行", "icon": "logistics", "color": "#4E8CFF", "type": "expense", "sort_order": 2},
    {"name": "购物", "icon": "cart-o", "color": "#B37FEB", "type": "expense", "sort_order": 3},
    {"name": "住房", "icon": "home-o", "color": "#36CFC9", "type": "expense", "sort_order": 4},
    {"name": "娱乐", "icon": "smile-o", "color": "#FF85C0", "type": "expense", "sort_order": 5},
    {"name": "医疗", "icon": "like-o", "color": "#FF4D4F", "type": "expense", "sort_order": 6},
    {"name": "教育", "icon": "notes-o", "color": "#597EF7", "type": "expense", "sort_order": 7},
    {"name": "通讯", "icon": "phone-o", "color": "#73D13D", "type": "expense", "sort_order": 8},
    {"name": "人情", "icon": "gift-o", "color": "#FFC53D", "type": "expense", "sort_order": 9},
    {"name": "其他", "icon": "more-o", "color": "#8C8C8C", "type": "expense", "sort_order": 10},
    # 收入分类
    {"name": "工资", "icon": "gold-coin-o", "color": "#52C41A", "type": "income", "sort_order": 1},
    {"name": "理财", "icon": "chart-trending-o", "color": "#13C2C2", "type": "income", "sort_order": 2},
    {"name": "红包", "icon": "gift-card-o", "color": "#FF7A45", "type": "income", "sort_order": 3},
    {"name": "其他收入", "icon": "balance-o", "color": "#8C8C8C", "type": "income", "sort_order": 4},
]


def _migrate_account_phone() -> None:
    """历史账号 username 即手机号，补齐 phone 并建立唯一索引。"""
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "UPDATE users SET phone = username "
                    "WHERE phone IS NULL AND username ~ '^1[3-9][0-9]{9}$'"
                )
            )
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_phone "
                    "ON users (phone)"
                )
            )
    except Exception:
        logger.exception("账号手机号迁移失败，请手动检查 users.phone")


def _migrate_account_wechat() -> None:
    """补齐微信登录字段与情侣模块共享开关，兼容已有数据库。"""
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS wx_openid VARCHAR(64)"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS wx_unionid VARCHAR(64)"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_url VARCHAR(512)"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS nickname VARCHAR(64)"))
        conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_wx_openid "
                "ON users (wx_openid)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_users_wx_unionid "
                "ON users (wx_unionid)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE couple_links ADD COLUMN IF NOT EXISTS "
                "share_ledger BOOLEAN NOT NULL DEFAULT TRUE"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE couple_links ADD COLUMN IF NOT EXISTS "
                "share_plans BOOLEAN NOT NULL DEFAULT TRUE"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE couple_links ADD COLUMN IF NOT EXISTS "
                "share_trips BOOLEAN NOT NULL DEFAULT TRUE"
            )
        )


def init_db() -> None:
    """建表并写入系统分类"""
    Base.metadata.create_all(bind=engine)
    _migrate_account_phone()
    _migrate_account_wechat()

    db = SessionLocal()
    try:
        existing_names = {name for (name,) in db.query(Category.name).all()}
        created = 0
        for item in SYSTEM_CATEGORIES:
            if item["name"] in existing_names:
                continue
            db.add(Category(**item))
            created += 1
        if created:
            db.commit()
            logger.info("初始化 %s 个记账分类", created)
    finally:
        db.close()
