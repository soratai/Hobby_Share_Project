from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, ledger, couple, plans, travel

# 创建API路由器
api_router = APIRouter()

# 注册各模块路由
api_router.include_router(auth.router, prefix="/v1")
api_router.include_router(users.router, prefix="/v1")
api_router.include_router(ledger.router, prefix="/v1")
api_router.include_router(couple.router, prefix="/v1")
api_router.include_router(plans.router, prefix="/v1")
api_router.include_router(travel.router, prefix="/v1")

# 示例：你可以像下面这样轻松添加新的路由模块
# api_router.include_router(products.router, prefix="/v1")
# api_router.include_router(orders.router, prefix="/v1")


# 健康检查接口（不需要JWT）
@api_router.get("/health", tags=["系统"])
async def health_check():
    return {"status": "healthy", "message": "Service is running"}