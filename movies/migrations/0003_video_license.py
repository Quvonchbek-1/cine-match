from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("movies", "0002_origin_country"),
    ]

    operations = [
        migrations.AddField(
            model_name="movie",
            name="video_license",
            field=models.CharField(blank=True, help_text="Masalan: Jamoat mulki (Public Domain) yoki CC BY — Blender Foundation", max_length=200, verbose_name="Video litsenziyasi"),
        ),
    ]
