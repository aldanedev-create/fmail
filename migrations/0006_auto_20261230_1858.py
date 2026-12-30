from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise import fields

class Migration(migrations.Migration):
    dependencies = [('models', '0005_auto_20261230_1853')]

    initial = False

    operations = [
        ops.AddField(
            model_name='Label',
            name='gmail_label_id',
            field=fields.CharField(null=True, max_length=64),
        ),
        ops.AddField(
            model_name='Label',
            name='source',
            field=fields.CharField(default='local', max_length=10),
        ),
        ops.AddField(
            model_name='Message',
            name='gmail_id',
            field=fields.CharField(null=True, max_length=64),
        ),
        ops.AddField(
            model_name='Message',
            name='gmail_thread_id',
            field=fields.CharField(null=True, max_length=64),
        ),
        ops.AddField(
            model_name='Message',
            name='source',
            field=fields.CharField(default='local', max_length=10),
        ),
        ops.AddField(
            model_name='Thread',
            name='gmail_thread_id',
            field=fields.CharField(null=True, max_length=64),
        ),
    ]
