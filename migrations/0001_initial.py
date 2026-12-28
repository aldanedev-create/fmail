from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.fields.base import OnDelete
from tortoise import fields

class Migration(migrations.Migration):
    initial = True

    operations = [
        ops.CreateModel(
            name='User',
            fields=[
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('email', fields.CharField(unique=True, max_length=190)),
                ('password_hash', fields.CharField(max_length=255)),
            ],
            options={'table': 'user', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
        ops.CreateModel(
            name='Message',
            fields=[
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('owner', fields.ForeignKeyField('models.User', source_field='owner_id', db_constraint=True, to_field='id', related_name='mailbox', on_delete=OnDelete.CASCADE)),
                ('folder', fields.CharField(max_length=10)),
                ('sender', fields.CharField(max_length=190)),
                ('recipient', fields.CharField(max_length=190)),
                ('subject', fields.CharField(max_length=200)),
                ('body', fields.TextField(unique=False)),
                ('read', fields.BooleanField(default=False)),
                ('starred', fields.BooleanField(default=False)),
                ('created_at', fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={'table': 'message', 'app': 'models', 'pk_attr': 'id', 'table_description': 'One row per mailbox copy, so each user can star or delete independently.'},
            bases=['Model'],
        ),
    ]
