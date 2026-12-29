from flaxon import Request
from flaxon.security import hash_password, verify_password

from core import rate_limit
from core.app_setup import get_inertia
from core.auth import client_ip, sign_in
from core.validation import clean
from models import User

from .module import accounts

LOGIN_LIMIT = 10           # per account, per 5 min
LOGIN_IP_LIMIT = 20        # per IP, per 5 min
REGISTER_IP_LIMIT = 10     # per IP, per 5 min
WINDOW_SECONDS = 300


@accounts.get("/login")
async def login_page(request: Request):
    return await get_inertia().render("Login", {}, request)


@accounts.post("/register")
async def register(request: Request):
    inertia = get_inertia()
    ip = client_ip(request)
    if not rate_limit.check(f"register:ip:{ip}", REGISTER_IP_LIMIT, WINDOW_SECONDS):
        return inertia.redirect(request, "/login",
                                errors={"email": "Too many sign-up attempts. Try again later."})

    data = await request.json()
    email, password = clean(data, "email", 190).lower(), str(data.get("password", ""))
    if "@" not in email or not 8 <= len(password) <= 128:
        return inertia.redirect(request, "/login", errors={"email": "Use a valid email and 8+ characters"})
    if await User.exists(email=email):
        return inertia.redirect(request, "/login", errors={"email": "That email is taken"})
    user = await User.create(email=email, password_hash=hash_password(password))
    await sign_in(request, user.id)
    return inertia.redirect(request, "/")


@accounts.post("/login")
async def login(request: Request):
    inertia = get_inertia()
    data = await request.json()
    email = clean(data, "email", 190).lower()
    ip = client_ip(request)

    # Rate limit on both dimensions: per IP and per account
    if not rate_limit.check(f"login:ip:{ip}", LOGIN_IP_LIMIT, WINDOW_SECONDS):
        return inertia.redirect(request, "/login",
                                errors={"email": "Too many attempts. Try again later."})
    if not rate_limit.check(f"login:email:{email}", LOGIN_LIMIT, WINDOW_SECONDS):
        return inertia.redirect(request, "/login",
                                errors={"email": "Too many attempts. Try again later."})

    user = await User.get_or_none(email=email)
    if not user or not verify_password(str(data.get("password", "")), user.password_hash):
        return inertia.redirect(request, "/login", errors={"email": "Wrong email or password"})
    await sign_in(request, user.id)
    return inertia.redirect(request, "/")


@accounts.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return get_inertia().redirect(request, "/login")
