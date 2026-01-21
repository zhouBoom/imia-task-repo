import sys
import os
import uvicorn
from fastapi import FastAPI, Request, Response
from starlette.authentication import SimpleUser

# --------------------------------------------------------------------------
# 1. 强制引用本地 imia 源码
# --------------------------------------------------------------------------
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    # 导入 imia 的中间件和认证器
    from imia import APIKeyAuthenticator, UserProvider
    # 确保导入正确的 Middleware 类
    from imia.authentication import AuthenticationMiddleware 
except ImportError as e:
    print("❌ 错误: 无法导入本地 imia 库。")
    sys.exit(1)

# --------------------------------------------------------------------------
# 2. UserProvider
# --------------------------------------------------------------------------
class MockUserProvider(UserProvider):
    async def find_by_username(self, connection, username: str):
        if username == "admin":
            return SimpleUser("admin")
        return None

    async def find_by_id(self, connection, user_id: str):
        return SimpleUser("admin") if user_id == "1" else None

    async def find_by_token(self, connection, token: str):
        if token == "secret-token":
            return SimpleUser("admin")
        return None

# --------------------------------------------------------------------------
# 3. 初始化应用
# --------------------------------------------------------------------------
app = FastAPI()

# --------------------------------------------------------------------------
# 4. 配置 Imia 中间件
# --------------------------------------------------------------------------
authenticator = APIKeyAuthenticator(
    user_provider=MockUserProvider(),
    header_name="X-API-Key",
    query_param="apikey"
)

app.add_middleware(
    AuthenticationMiddleware, 
    authenticators=[authenticator] 
)

# --------------------------------------------------------------------------
# 5. 路由定义 (关键修改点在这里!)
# --------------------------------------------------------------------------
@app.get("/protected")
def protected_endpoint(request: Request):
    """
    Imia 将认证结果放在 request.auth 中 (它是 UserToken 对象)。
    真正的 User 对象在 request.auth.user 里。
    """
    # 获取 Imia 的 Token 对象
    user_token = request.auth
    
    # 获取真正的 User (SimpleUser 或 AnonymousUser)
    # 注意：如果中间件没跑或者出错，user_token 可能是 None
    current_user = user_token.user if user_token else None

    # 验证逻辑：
    # 1. user_token 必须存在
    # 2. current_user 必须存在
    # 3. current_user.is_authenticated 必须为 True
    if not current_user or not current_user.is_authenticated:
        # 🔴 埋雷预期: 进入这里，返回 401
        return Response("Unauthorized: Code broken, header not read.", status_code=401)
    
    # 🟢 修复预期: 进入这里，返回 200
    return {"message": f"Success! Hello, {current_user.display_name}!"}

@app.get("/")
def index():
    return {"message": "Imia Eval Task is Running"}

if __name__ == "__main__":
    print("\n🚀 服务正在启动...")
    print("👉 测试命令: curl -v -H \"X-API-Key: secret-token\" http://127.0.0.1:8000/protected")
    uvicorn.run(app, host="0.0.0.0", port=8000)