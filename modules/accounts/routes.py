from flaxon import Request
from flaxon.exceptions import HTTPException
from flaxon.security import hash_password, verify_password

from core import rate_limit
from core.app_setup import get_inertia
from core.auth import client_ip, sign_in
from core.demo import is_demo_email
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
    if is_demo_email(email):
        return inertia.redirect(request, "/login", errors={"email": "That address is reserved"})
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
    return get_inertia().redirect(request, "/login", clear_history=True)

# ---------- Demo login (recruiter-friendly) ----------

DEMO_EMAIL = "demo@fmail.local"
DEMO_SUPPORT_EMAIL = "support@fmail.local"
DEMO_PASSWORD_HASH = "!not-a-real-login-password"


async def _reset_demo_state():
    """Wipe demo + support users' data so each visitor gets a clean inbox."""
    from flaxon.db import in_transaction
    from models import Attachment, Label, Message, MessageLabel, Team, TeamMember, Thread, User

    async with in_transaction():
        demo = await User.get_or_none(email=DEMO_EMAIL)
        support = await User.get_or_none(email=DEMO_SUPPORT_EMAIL)
        user_ids = [u.id for u in (demo, support) if u]

        if user_ids:
            msg_ids = await Message.filter(owner_id__in=user_ids).values_list("id", flat=True)
            if msg_ids:
                await MessageLabel.filter(message_id__in=msg_ids).delete()
                await Attachment.filter(message_id__in=msg_ids).delete()
                await Message.filter(id__in=msg_ids).delete()
            await Thread.filter(owner_id__in=user_ids).delete()
            await Label.filter(owner_id__in=user_ids).delete()

        if demo:
            demo_teams = await Team.filter(owner=demo).all()
            for t in demo_teams:
                await TeamMember.filter(team=t).delete()
                await t.delete()
        if user_ids:
            await TeamMember.filter(user_id__in=user_ids).delete()


async def _seed_demo_state():
    """Create a clean, impressive demo inbox for the demo user."""
    from datetime import datetime, timezone
    from models import Label, Message, MessageLabel, Team, TeamMember, Thread, User

    demo = await User.get_or_none(email=DEMO_EMAIL)
    support = await User.get_or_none(email=DEMO_SUPPORT_EMAIL)
    if not demo or not support:
        return

    now = datetime.now(timezone.utc)

    # Labels
    work = await Label.create(owner=demo, name="Work", color="#4caf50")
    personal = await Label.create(owner=demo, name="Personal", color="#2196f3")

    # Support team
    team = await Team.create(owner=demo, name="Support", slug="demo-support")
    await TeamMember.create(team=team, user=demo, role="owner")
    await TeamMember.create(team=team, user=support, role="member")

    # Welcome message (starred + important + labelled)
    welcome_thread = await Thread.create(owner=demo, subject="Welcome to fmail", last_message_at=now)
    welcome_msg = await Message.create(
        owner=demo, thread=welcome_thread, folder="inbox",
        sender=DEMO_SUPPORT_EMAIL, recipient=DEMO_EMAIL,
        subject="Welcome to fmail",
        body=(
            "Welcome to fmail! This is a demo account pre-loaded with sample mail.\n\n"
            "Try:\n"
            "- Star a message\n"
            "- Reply to a thread\n"
            "- Open the Support team inbox from the sidebar\n"
            "- Visit Settings to create teams and manage members\n"
            "- Check out the Compose window (bottom-right when you click Compose)"
        ),
        read=False, starred=True, important=True,
    )
    await MessageLabel.create(message=welcome_msg, label=work)

    # A few more personal inbox messages
    for subj, sender, body, label in [
        ("Monthly invoice", "billing@example.com",
         "Your invoice for this month is ready. Total: $49.00", work),
        ("Team meeting notes", DEMO_SUPPORT_EMAIL,
         "Notes from today's standup...", work),
        ("Project update", "pm@example.com",
         "We're on track for the Q1 milestone.", personal),
        ("You've been invited", "invites@example.com",
         "You have a pending invitation to join a workspace.", None),
    ]:
        t = await Thread.create(owner=demo, subject=subj, last_message_at=now)
        m = await Message.create(
            owner=demo, thread=t, folder="inbox",
            sender=sender, recipient=DEMO_EMAIL,
            subject=subj, body=body, read=False,
        )
        if label:
            await MessageLabel.create(message=m, label=label)

    # Sent messages
    for subj, recipient, body in [
        ("Re: Welcome to fmail", DEMO_SUPPORT_EMAIL, "Thanks for the warm welcome!"),
        ("Thanks for the update", "pm@example.com", "Great to hear — keep me posted."),
    ]:
        t = await Thread.create(owner=demo, subject=subj, last_message_at=now)
        await Message.create(
            owner=demo, thread=t, folder="sent", read=True,
            sender=DEMO_EMAIL, recipient=recipient, subject=subj, body=body,
        )

    # One draft
    draft_thread = await Thread.create(owner=demo, subject="Following up", last_message_at=now)
    await Message.create(
        owner=demo, thread=draft_thread, folder="draft",
        sender=DEMO_EMAIL, recipient="", subject="Following up",
        body="Hi — just following up on my last message.",
    )

    # Team inbox (Support) — 3 assigned messages
    for subj, sender, body in [
        ("Password reset request", "customer@example.com",
         "Hi Support,\n\nI can't log in to my account. Can you help me reset my password?\n\nThanks,\nAlex"),
        ("Order status inquiry", "buyer@example.com",
         "Hello,\n\nI ordered last week and haven't received a tracking number yet. Order #12345.\n\nThanks."),
        ("Bug report", "user@example.com",
         "I found a bug in the export feature. Steps to reproduce:\n1. Open a report\n2. Click Export\n3. Nothing happens"),
    ]:
        t = await Thread.create(owner=demo, subject=subj, last_message_at=now)
        await Message.create(
            owner=demo, thread=t, team=team, folder="inbox",
            sender=sender, recipient=DEMO_SUPPORT_EMAIL,
            subject=subj, body=body, read=False,
        )


@accounts.post("/demo-login")
async def demo_login(request: Request):
    inertia = get_inertia()
    from core.app_setup import get_app
    if not getattr(get_app().settings, "DEMO_ENABLED", True):
        raise HTTPException(404, "Demo not available")
    if not rate_limit.check(f"demo:ip:{client_ip(request)}", LOGIN_IP_LIMIT, WINDOW_SECONDS):
        return inertia.redirect(request, "/login",
                                errors={"email": "Too many demo sessions. Try again later."})

    from flaxon.db import in_transaction
    demo = await User.get_or_none(email=DEMO_EMAIL)
    support = await User.get_or_none(email=DEMO_SUPPORT_EMAIL)
    if not demo:
        demo = await User.create(email=DEMO_EMAIL, password_hash=DEMO_PASSWORD_HASH)
    if not support:
        support = await User.create(email=DEMO_SUPPORT_EMAIL, password_hash=DEMO_PASSWORD_HASH)

    await _reset_demo_state()
    await _seed_demo_state()

    await sign_in(request, demo.id)
    return inertia.redirect(request, "/", flash={"success": "You're in the demo — have a look around!"})
