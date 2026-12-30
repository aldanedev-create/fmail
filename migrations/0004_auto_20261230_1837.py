from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.fields.base import OnDelete
from tortoise import fields

class Migration(migrations.Migration):
    dependencies = [('models', '0003_auto_20261230_1831')]

    initial = False

    operations = [
        ops.CreateModel(
            name='UserSettings',
            fields=[
                ('id', fields.IntField(generated=True, primary_key=True, unique=True, db_index=True)),
                ('user', fields.OneToOneField('models.User', source_field='user_id', db_constraint=True, to_field='id', related_name='settings', on_delete=OnDelete.CASCADE)),
                ('signature_html', fields.TextField(default='', unique=False)),
                ('signature_enabled', fields.BooleanField(default=False)),
            ],
            options={'table': 'usersettings', 'app': 'models', 'pk_attr': 'id'},
            bases=['Model'],
        ),
    ]
