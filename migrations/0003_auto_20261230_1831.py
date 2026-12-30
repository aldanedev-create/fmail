from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise import fields

class Migration(migrations.Migration):
    dependencies = [('models', '0002_auto_20261229_0014')]

    initial = False

    operations = [
        ops.AddField(
            model_name='Message',
            name='important',
            field=fields.BooleanField(default=False),
        ),
    ]
