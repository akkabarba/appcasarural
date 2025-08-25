from django.core.management.base import BaseCommand
from votos.models import Participant

class Command(BaseCommand):
    help = "Crea participantes y un admin"

    def handle(self, *args, **kwargs):
        names = [
            "Jaime", "Pitillo", "Andrés", "Grillo", "Nacho", "Edu", "Tejera", "Joaquín",
            "Javi", "Álvaro", "Ignacio", "Maperi", "Capi", "Migue", "Massi", "Samu",
            "Elena", "Lucía", "Nieves",
        ]

        for i, n in enumerate(names, start=1):
            Participant.objects.get_or_create(name=n, defaults={"code": f"p{i:02d}"})

        admin, _ = Participant.objects.get_or_create(
            name="ADMIN",
            defaults={"code": "admin", "is_admin": True}
        )
        admin.is_admin = True
        admin.save()

        self.stdout.write(self.style.SUCCESS("Participantes creados. Admin code=admin"))
