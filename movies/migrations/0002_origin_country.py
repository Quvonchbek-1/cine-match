from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("movies", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="movie",
            name="origin_country",
            field=models.CharField(blank=True, db_index=True, help_text="ISO kodlar vergul bilan, masalan: UZ yoki US,GB", max_length=50, verbose_name="Ishlab chiqarilgan davlat kodi"),
        ),
        migrations.AddField(
            model_name="movie",
            name="original_language",
            field=models.CharField(blank=True, max_length=10, verbose_name="Asl tili"),
        ),
    ]
