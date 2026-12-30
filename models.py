from flaxon.db import Model, fields


class User(Model):
    id = fields.IntField(primary_key=True)
    email = fields.CharField(max_length=190, unique=True)
    password_hash = fields.CharField(max_length=255)


class Thread(Model):
    id = fields.IntField(primary_key=True)
    owner = fields.ForeignKeyField("models.User", related_name="threads")
    subject = fields.CharField(max_length=200, default="")
    gmail_thread_id = fields.CharField(max_length=64, null=True)
    last_message_at = fields.DatetimeField(auto_now_add=True)


class Message(Model):
    """One row per mailbox copy — each user can star or delete independently."""

    id = fields.IntField(primary_key=True)
    owner = fields.ForeignKeyField("models.User", related_name="mailbox")
    thread = fields.ForeignKeyField("models.Thread", related_name="messages", null=True)
    folder = fields.CharField(max_length=10)  # inbox | sent | trash | draft
    previous_folder = fields.CharField(max_length=10, null=True)  # for trash restore
    external_id = fields.CharField(max_length=255, null=True)  # inbound dedupe
    sender = fields.CharField(max_length=190)
    recipient = fields.CharField(max_length=190)
    subject = fields.CharField(max_length=200)
    body = fields.TextField()
    body_html = fields.TextField(null=True)
    read = fields.BooleanField(default=False)
    starred = fields.BooleanField(default=False)
    important = fields.BooleanField(default=False)
    status = fields.CharField(max_length=10, default="sent")  # pending | sent | failed
    source = fields.CharField(max_length=10, default="local")  # local | gmail
    gmail_id = fields.CharField(max_length=64, null=True)
    gmail_thread_id = fields.CharField(max_length=64, null=True)
    team = fields.ForeignKeyField("models.Team", related_name="messages", null=True)
    created_at = fields.DatetimeField(auto_now_add=True)


class Attachment(Model):
    id = fields.IntField(primary_key=True)
    owner = fields.ForeignKeyField("models.User", related_name="uploads")
    message = fields.ForeignKeyField("models.Message", related_name="attachments", null=True)
    filename = fields.CharField(max_length=255)
    content_type = fields.CharField(max_length=120)
    size = fields.IntField()
    storage_key = fields.CharField(max_length=255)
    created_at = fields.DatetimeField(auto_now_add=True)
    created_at = fields.DatetimeField(auto_now_add=True)  # relative path under ATTACHMENTS_DIR


class Label(Model):
    id = fields.IntField(primary_key=True)
    owner = fields.ForeignKeyField("models.User", related_name="labels")
    name = fields.CharField(max_length=60)
    color = fields.CharField(max_length=7, default="#6b7280")
    source = fields.CharField(max_length=10, default="local")
    gmail_label_id = fields.CharField(max_length=64, null=True)


class MessageLabel(Model):
    id = fields.IntField(primary_key=True)
    message = fields.ForeignKeyField("models.Message", related_name="label_links")
    label = fields.ForeignKeyField("models.Label", related_name="message_links")

class UserSettings(Model):
    id = fields.IntField(primary_key=True)
    user = fields.OneToOneField("models.User", related_name="settings")
    signature_html = fields.TextField(default="")
    signature_enabled = fields.BooleanField(default=False)

class GmailAccount(Model):
    """Connected Gmail account for one fmail user."""

    id = fields.IntField(primary_key=True)
    user = fields.ForeignKeyField("models.User", related_name="gmail_accounts")
    email = fields.CharField(max_length=190)
    access_token = fields.TextField()
    refresh_token = fields.TextField()
    token_expires_at = fields.DatetimeField()
    last_sync_at = fields.DatetimeField(null=True)
    sync_cursor = fields.CharField(max_length=255, null=True)  # Gmail historyId
    created_at = fields.DatetimeField(auto_now_add=True)

class Team(Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=80)
    slug = fields.CharField(max_length=80, unique=True)
    owner = fields.ForeignKeyField("models.User", related_name="owned_teams")
    created_at = fields.DatetimeField(auto_now_add=True)


class TeamMember(Model):
    id = fields.IntField(primary_key=True)
    team = fields.ForeignKeyField("models.Team", related_name="members")
    user = fields.ForeignKeyField("models.User", related_name="team_memberships")
    role = fields.CharField(max_length=10, default="member")  # owner | member
    joined_at = fields.DatetimeField(auto_now_add=True)
