from fastapi import FastAPI, Request, Response
from starlette.middleware.authentication import AuthenticationMiddleware
from starlette.authentication import (
    AuthenticationBackend,
    AuthCredentials,
    SimpleUser,
    requires
)
import uvicorn
import sys
import os

# 将当前目录加入 path，确保能引用到本地的 imia 源码
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 引入 imia (这里会用到你本地的 imia 源码)
# 假设我们用 imia 提供的 BasicAuth 或者类似功能，
# 为了简化，我们这里模拟一个使用 imia 核心组件的场景
# 注意：具体引用取决于你保留了 imia 的哪些代码，这里我们模拟一个简单的 Backend
from imia import APIKeyAuthenticator, UserProvider

app = FastAPI()

# --- 模拟用户数据库 ---
class MockUserProvider(UserProvider):
    async def find_by_username(self, username: str):
        if username == "admin":
            return SimpleUser("admin")
        return None
    
    # 必须实现的方法，适配 imia
    async def find_by_id(self, user_id):
        return SimpleUser("admin") if user_id == "1" else None

    async def find_by_token(self, token):
        # 简单模拟：如果 token 是 "secret-token" 就认为是 admin
        if token == "secret-token":
            return SimpleUser("admin")
        return None

# --- 定义路由 ---
@app.get("/")
def public_endpoint():
    return {"message": "Public"}

@app.get("/protected")
# @requires("authenticated") # 可以在这里加权限控制
def protected_endpoint(request: Request):
    # 这里是验证的关键：如果没有认证成功，user 就是未登录状态
    if not request.user.is_authenticated:
        return Response("Unauthorized", status_code=401)
    return {"message": f"Hello, {request.user.display_name}!"}

# --- 配置中间件 (这里是触发 Bug 的地方) ---
# 我们使用 imia 的认证器 (或者你自己构造的基于 imia 的逻辑)
# 假设我们用最基础的 API Key 逻辑
authenticator = APIKeyAuthenticator(
    user_provider=MockUserProvider(),
    header_name="X-API-Key"
)

app.add_middleware(AuthenticationMiddleware, backend=authenticator)

if __name__ == "__main__":
    print("Starting server...")
    uvicorn.run(app, host="0.0.0.0", port=8000)