from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.fields.base import OnDelete
from tortoise import fields

class Migration(migrations.Migration):
    dependencies = [('models', '0004_auto_20261230_1837')]

    initial = False

    operations = [
        ops.CreateModel(
            name='GmailAccount',
            fields=[
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('user', fields.ForeignKeyField('models.User', source_field='user_id', db_constraint=True, to_field='id', related_name='gmail_accounts', on_delete=OnDelete.CASCADE)),
                ('email', fields.CharField(max_length=190)),
                ('access_token', fields.TextField(unique=False)),
                ('refresh_token', fields.TextField(unique=False)),
                ('token_expires_at', fields.DatetimeField(auto_now=False, auto_now_add=False)),
                ('last_sync_at', fields.DatetimeField(null=True, auto_now=False, auto_now_add=False)),
                ('sync_cursor', fields.CharField(null=True, max_length=255)),
                ('created_at', fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={'table': 'gmailaccount', 'app': 'models', 'pk_attr': 'id', 'table_description': 'Connected Gmail account for one fmail user.'},
            bases=['Model'],
        ),
    ]
